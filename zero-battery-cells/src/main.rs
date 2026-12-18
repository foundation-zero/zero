mod cells;
mod config;
mod decoder;
mod mapping;
mod mqtt;
mod netvar;
mod nvl;
mod reassembly;
mod throttle;
mod udp;

use crate::cells::ModuleFrame;
use crate::config::PipelineConfig;
use crate::decoder::Decoder;
use crate::mqtt::{MqttGone, MqttPublisher, PublishError};
use crate::throttle::log_event;
use anyhow::{bail, Context, Result};
use clap::{Parser, Subcommand};
use futures_util::{StreamExt, TryStreamExt};
use nom::multi::{length_data, many0};
use nom::number::complete::le_u32;
use nom::Parser as _;
use std::backtrace::{Backtrace, BacktraceStatus};
use std::io::IsTerminal;
use std::net::SocketAddr;
use std::process::ExitCode;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};
use tokio::net::UdpSocket;
use tokio::signal::unix::{signal, SignalKind};
use tokio::sync::mpsc::Receiver;
use tokio::task::JoinSet;
use tokio_stream::wrappers::ReceiverStream;
use tracing::{debug, error, info, warn};
use tracing_subscriber::filter::LevelFilter;
use tracing_subscriber::EnvFilter;
use zero_readiness::{Readiness, STATUS_FILE};

/// Module-frame backlog between the UDP listener and the MQTT publisher, before drops.
///
/// Frames are fixed-size and heap-free, so the queue's footprint is bounded by
/// this capacity alone.
const FRAME_QUEUE: usize = 4096;

/// Warning throttle: warnings fire on the first occurrence and every Nth after it.
const WARNING_LOG_INTERVAL: u64 = 500;

#[derive(Parser, Debug)]
#[command(name = "zero-battery-cells")]
#[command(about = "CODESYS NetVar battery cell telemetry: UDP in, MQTT out")]
struct Cli {
    #[command(subcommand)]
    command: Option<Commands>,
}

#[derive(Subcommand, Debug)]
enum Commands {
    /// Run the UDP to MQTT pipeline (default)
    Run,
    /// Decode datagrams and print the frames; bring-up tool for PLC traffic
    Dissect {
        /// Read length-prefixed (u32 LE length + datagram) records
        /// from this file instead of binding UDP
        #[arg(long, value_name = "FILE")]
        file: Option<String>,
    },
}

#[tokio::main]
async fn main() -> Result<ExitCode> {
    dotenvy::dotenv().ok();
    setup_logging()?;

    let cli = Cli::parse();
    let outcome = match cli.command.unwrap_or(Commands::Run) {
        Commands::Run => run().await,
        Commands::Dissect { file } => dissect(file.as_deref()).await,
    };
    // Logged, so the reason the process stops reaches the logs as an error line too.
    if let Err(error) = outcome {
        error!(error = %format_args!("{error:#}"), "Stopped on error");
        return Ok(ExitCode::FAILURE);
    }
    Ok(ExitCode::SUCCESS)
}

/// Log every record, ours and the crates', to stdout: JSON lines, or text with
/// `LOG_FORMAT=text` (the default on a terminal). `RUST_LOG` sets the level, `info` when unset.
/// Panics are logged as errors, with a `backtrace` field when `RUST_BACKTRACE` asks for one.
fn setup_logging() -> Result<()> {
    let filter = EnvFilter::builder()
        .with_default_directive(LevelFilter::INFO.into())
        .from_env()
        .context("RUST_LOG is not a valid filter")?;
    let format = std::env::var("LOG_FORMAT").unwrap_or_default();
    let json = match format.to_lowercase().as_str() {
        "json" => true,
        "text" => false,
        "" => !std::io::stdout().is_terminal(),
        _ => bail!("LOG_FORMAT must be json or text, not {format:?}"),
    };
    let logs = tracing_subscriber::fmt()
        .with_env_filter(filter)
        .with_writer(std::io::stdout);
    if json {
        logs.json()
            .flatten_event(true)
            .with_current_span(false)
            .with_span_list(false)
            .init();
    } else {
        logs.with_ansi(false).init();
    }
    std::panic::set_hook(Box::new(|panic| {
        let backtrace = Backtrace::capture();
        if backtrace.status() == BacktraceStatus::Captured {
            error!(%panic, %backtrace, "Panicked");
        } else {
            error!(%panic, "Panicked");
        }
    }));
    Ok(())
}

async fn run() -> Result<()> {
    // First, so a restarted container does not inherit the previous run's `ready:` line.
    let readiness = Readiness::new(STATUS_FILE, "mqtt: connecting");
    let config = PipelineConfig::load().context("Failed to load configuration")?;
    run_pipeline(&config, &mqtt_client_id(), readiness).await
}

/// Run the pipeline until a task stops or ctrl-c.
///
/// A broker outage alone never ends it (ADR 0001): the connection task retries
/// for as long as the outage lasts and only returns once it gives up.
async fn run_pipeline(
    config: &PipelineConfig,
    client_id: &str,
    readiness: Readiness,
) -> Result<()> {
    let decoder = Decoder::load(config)?;
    let (publisher, connection) = MqttPublisher::new(&config.app, client_id);

    let (frame_tx, frame_rx) = tokio::sync::mpsc::channel(FRAME_QUEUE);

    let mut tasks = JoinSet::new();
    tasks.spawn(connection.run(readiness));
    tasks.spawn(udp::run(config.app.udp_port, decoder, frame_tx));
    tasks.spawn(publish_task(publisher, frame_rx));
    await_tasks(&mut tasks).await
}

/// Module frames reach the broker.
///
/// Publish outcomes are try-stream items: only the MQTT client dying
/// (`Request`) terminates the pipeline, the same cascade as the UDP listener's
/// `MqttGone`. A stalled broker (`Timeout`) drops the message but keeps the
/// stream flowing, because rumqttc reconnects on its own.
///
/// The timeout counter is cumulative: unlike transient decode drops, publish
/// drops mean a broker stall in progress, and a running total reads clearer.
async fn publish_task(mqtt: MqttPublisher, frames: Receiver<ModuleFrame<'static>>) {
    let publisher = &mqtt;
    let timeouts = AtomicU64::new(0);
    let outcome = ReceiverStream::new(frames)
        .then(move |frame| async move { (frame, publisher.publish(&frame).await) })
        .map(|(frame, outcome)| match outcome {
            Ok(()) => {
                debug!(
                    pack = frame.pack,
                    string = frame.string,
                    module = frame.module,
                    "Frame published"
                );
                Ok(())
            }
            Err(PublishError::Timeout) => {
                let occurrences = timeouts.fetch_add(1, Ordering::Relaxed) + 1;
                if log_event(occurrences, WARNING_LOG_INTERVAL) {
                    warn!(
                        pack = frame.pack,
                        dropped = occurrences,
                        "MQTT stalled, frame dropped"
                    );
                }
                Ok(())
            }
            // Already logged by the publisher; one frame lost, the stream flows on.
            Err(PublishError::Encode) => Ok(()),
            Err(PublishError::Request) => Err(MqttGone),
        })
        .try_for_each(|()| std::future::ready(Ok(())))
        .await;

    match outcome {
        Ok(()) => debug!("Frame stream closed"),
        Err(gone) => error!(error = %gone, "Publisher halted"),
    }
}

/// Keep the pipeline tasks alive: end when a task stops, or on a shutdown signal.
///
/// Any task ending means the pipeline is broken, so the rest are aborted (the
/// UDP listener may sit in `recv_from` indefinitely and would otherwise keep the
/// drain waiting) and the process exits with an error for the container
/// runtime to restart it. A shutdown signal aborts everything and exits cleanly.
async fn await_tasks(tasks: &mut JoinSet<()>) -> Result<()> {
    let outcome = tokio::select! {
        biased;

        result = tasks.join_next() => match result {
            Some(Ok(())) => Err(anyhow::anyhow!("a pipeline task stopped")),
            Some(Err(e)) => Err(anyhow::anyhow!("a pipeline task failed: {e}")),
            None => Ok(()),
        },

        result = shutdown_signal() => result,
    };
    tasks.abort_all();
    while let Some(result) = tasks.join_next().await {
        match result {
            Err(e) if !e.is_cancelled() => {
                error!(error = %e, "Pipeline task failed during shutdown");
            }
            _ => {}
        }
    }
    outcome
}

/// Wait for SIGINT or SIGTERM; as PID 1 the process ignores an unhandled SIGTERM.
async fn shutdown_signal() -> Result<()> {
    let mut terminate = signal(SignalKind::terminate())?;
    let name = tokio::select! {
        result = tokio::signal::ctrl_c() => result.map(|()| "SIGINT")?,
        _ = terminate.recv() => "SIGTERM",
    };
    info!(signal = name, "Shutting down");
    Ok(())
}

/// A unique client id per process, so a restart cannot collide with a session
/// the broker still holds.
fn mqtt_client_id() -> String {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_or_default(|since| since.as_nanos());
    format!("zero-battery-cells-{:05x}", nanos % 0xffff_ffff_ffff)
}

/// Decode datagrams and log their frames without publishing: for bring-up against PLC traffic.
async fn dissect(recording: Option<&str>) -> Result<()> {
    let config = PipelineConfig::load().context("Failed to load configuration")?;
    let mut decoder = Decoder::load(&config)?;
    let prefix = &config.app.mqtt_prefix;
    match recording {
        Some(path) => dissect_file(&mut decoder, prefix, path),
        None => dissect_live(&mut decoder, prefix, config.app.udp_port).await,
    }
}

/// Replay a recording of `u32 LE length + datagram` records through the decoder.
fn dissect_file(decoder: &mut Decoder, prefix: &str, path: &str) -> Result<()> {
    let recording = std::fs::read(path).with_context(|| format!("Failed to read {path}"))?;
    let parsed: nom::IResult<&[u8], Vec<&[u8]>> =
        many0(length_data(le_u32)).parse(recording.as_slice());
    let (rest, records) = parsed.map_err(|error| anyhow::anyhow!("{error} in {path}"))?;
    if !rest.is_empty() {
        bail!(
            "truncated or malformed recording: {} unexpected byte(s) in {}",
            rest.len(),
            path
        );
    }

    let recorded_source: SocketAddr = "0.0.0.0:0"
        .parse()
        .context("invalid built-in sender address")?;
    for record in records {
        log_datagram(decoder, prefix, recorded_source, record);
    }
    Ok(())
}

/// Bind UDP and log streams as they arrive; ctrl-c ends the session.
async fn dissect_live(decoder: &mut Decoder, prefix: &str, port: u16) -> Result<()> {
    let address = format!("0.0.0.0:{port}");
    let socket = UdpSocket::bind(&address)
        .await
        .with_context(|| format!("Failed to bind UDP port {address}"))?;
    info!(address, "Listening (ctrl-c ends the session)");

    let mut buffer = vec![0u8; 65535];
    loop {
        tokio::select! {
            result = socket.recv_from(&mut buffer) => {
                match result {
                    Ok((amount, source)) => {
                        log_datagram(decoder, prefix, source, &buffer[..amount]);
                    }
                    Err(error) => warn!(%error, "Receive failed"),
                }
            }
            _ = tokio::signal::ctrl_c() => break,
        }
    }
    Ok(())
}

/// Log one datagram's frames with the topic each would go to, or the reason it was dropped.
fn log_datagram(decoder: &mut Decoder, prefix: &str, source: SocketAddr, bytes: &[u8]) {
    match decoder.decode(source, bytes) {
        Ok(frames) => {
            for frame in frames.into_iter().flatten() {
                let topic = frame.topic(prefix);
                match serde_json::to_string(&frame) {
                    Ok(payload) => info!(topic, %payload, "Frame"),
                    Err(error) => warn!(topic, %error, "Frame not serialisable"),
                }
            }
        }
        Err(reason) => warn!(%source, error = %format_args!("{reason:#}"), "Datagram dropped"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::config::AppConfig;
    use std::time::Duration;

    /// A port nothing listens on, so every connection attempt is refused.
    fn closed_port() -> u16 {
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        listener.local_addr().unwrap().port()
    }

    #[tokio::test(start_paused = true)]
    async fn a_broker_outage_does_not_end_the_pipeline() {
        let config = PipelineConfig {
            app: AppConfig {
                mqtt_host: "127.0.0.1".to_string(),
                mqtt_port: closed_port(),
                mqtt_prefix: "battery".to_string(),
                udp_port: 0,
                mqtt_username: None,
                mqtt_password: None,
            },
            nvl_file: "spec/KEB6_FOX_05_41_1_NVL_Declaration.txt".to_string(),
            owned_list_ids: None,
        };
        let path = std::env::temp_dir().join(format!("pipeline-outage-{}", std::process::id()));
        let readiness = Readiness::new(&path, "mqtt: connecting");

        // Longer than the 15 minute not-ready exit this replaced.
        let outage = Duration::from_mins(20);
        let pipeline = tokio::time::timeout(outage, run_pipeline(&config, "test", readiness));

        assert!(
            pipeline.await.is_err(),
            "the pipeline ended during the outage"
        );
        let status = std::fs::read_to_string(&path).unwrap();
        assert!(status.starts_with("not ready: mqtt: I/O: Connection refused"));
    }
}

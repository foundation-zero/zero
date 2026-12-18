mod app_config;
mod asyncapi;
mod config;
mod layout;
mod metrics;
mod mqtt;
mod parser;

use crate::app_config::AppConfig;
use crate::config::{load_config, Port, UdpChannels};
use crate::layout::{Layout, TopicMap};
use crate::metrics::{should_log_repeated, MqttMetrics, PortMetrics};
use crate::mqtt::{MqttConnection, MqttHandler, PublishError};
use anyhow::{bail, Context, Result};
use clap::{Parser, Subcommand};
use std::backtrace::{Backtrace, BacktraceStatus};
use std::collections::hash_map::RandomState;
use std::collections::HashMap;
use std::hash::{BuildHasher, Hasher};
use std::io::IsTerminal;
use std::net::SocketAddr;
use std::path::PathBuf;
use std::process::ExitCode;
use std::sync::Arc;
use std::time::Duration;
use tokio::net::UdpSocket;
use tokio::signal::unix::{signal, SignalKind};
use tokio::sync::mpsc::error::TrySendError;
use tokio::sync::mpsc::{Receiver, Sender};
use tokio::task::{JoinHandle, JoinSet};
use tokio_stream::wrappers::ReceiverStream;
use tokio_stream::StreamExt;
use tracing::{debug, error, info, warn};
use tracing_subscriber::filter::LevelFilter;
use tracing_subscriber::EnvFilter;
use zero_readiness::{Readiness, STATUS_FILE};

/// How often the watchdog checks that each port is still receiving packets.
const WATCHDOG_INTERVAL: Duration = Duration::from_secs(10);

/// Number of watchdog ticks between counter summaries.
const SUMMARY_EVERY_TICKS: u32 = 6;

#[derive(Parser, Debug)]
#[command(name = "zero-fiber-optics")]
#[command(about = "UDP fiber optics adapter with MQTT publishing")]
struct Cli {
    #[arg(value_name = "CONFIG", default_value = "./example/config.xml")]
    config: String,

    #[command(subcommand)]
    command: Option<Commands>,
}

#[derive(Subcommand, Debug)]
enum Commands {
    /// Run the adapter (default)
    Run,
    /// Write the AsyncAPI spec to a file and exit
    GenerateAsyncapi {
        /// File to write the spec to
        output_file: PathBuf,
    },
    /// Send an example UDP packet for the example config schema
    SendExample,
}

#[tokio::main]
async fn main() -> Result<ExitCode> {
    dotenvy::dotenv().ok();
    setup_logging()?;

    // Logged, so the reason the process stops reaches the logs as an error line too.
    if let Err(error) = execute(Cli::parse()).await {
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

async fn execute(cli: Cli) -> Result<()> {
    let config = read_runtime_config(&cli.config)?;

    match cli.command.unwrap_or(Commands::Run) {
        Commands::GenerateAsyncapi { output_file } => {
            let app_config =
                AppConfig::load().context("Failed to load application configuration")?;
            let topic_map = TopicMap::new();
            let schema = asyncapi::build_schema(&config, &app_config.mqtt_prefix, &topic_map)?;
            // Built before writing, so a failure leaves the previous spec in place.
            let spec = serde_json::to_string_pretty(&schema)?;
            std::fs::write(&output_file, format!("{spec}\n"))
                .with_context(|| format!("Failed to write {}", output_file.display()))?;
        }
        Commands::Run => {
            // First, so a restarted container does not inherit the previous run's `ready:` line.
            let readiness = Readiness::new(STATUS_FILE, "mqtt: connecting");
            let app_config =
                AppConfig::load().context("Failed to load application configuration")?;
            let client_id = mqtt_client_id();
            log_startup_config(&config, &app_config, &client_id);
            run_adapter(config.ports, &app_config, &client_id, readiness).await?;
        }
        Commands::SendExample => {
            send_example_packet(&config).await?;
        }
    }

    Ok(())
}

/// Run the port tasks and the MQTT connection until the port tasks end, a
/// shutdown signal arrives, or the connection gives up.
///
/// A broker outage alone never ends it (ADR 0001): the connection task retries
/// for as long as the outage lasts and only returns once it gives up.
async fn run_adapter(
    ports: Vec<Port>,
    app_config: &AppConfig,
    client_id: &str,
    readiness: Readiness,
) -> Result<()> {
    let (mqtt_handler, connection) = create_mqtt_handler(app_config, client_id);
    let mqtt_metrics = mqtt_handler.metrics();
    let topic_map = Arc::new(TopicMap::new());
    let (handles, port_metrics) = spawn_port_tasks(ports, &mqtt_handler, &topic_map);
    // The watchdog is deliberately kept out of `handles`. It loops forever,
    // so including it there would mean the process never exits: a failed
    // bind would leave a running-but-idle pod instead of one Kubernetes
    // restarts. Detached, it only runs as long as the port tasks do.
    let _watchdog = spawn_watchdog_task(port_metrics, mqtt_metrics);

    tokio::select! {
        () = await_tasks(handles) => Ok(()),
        result = shutdown_signal() => result,
        // The connection task has logged why it stopped.
        _ = tokio::spawn(connection.run(readiness)) => bail!("MQTT connection given up"),
    }
}

fn packet_for_example_config(port: &Port) -> Result<Vec<u8>> {
    if port.variables.len() < 3 {
        bail!("Expected at least 3 variables (UnSignedInt32, SignedInt16, 8BitBoolRegister)");
    }

    if port.variables[0].var_type != "UnSignedInt32"
        || port.variables[1].var_type != "SignedInt16"
        || port.variables[2].var_type != "8BitBoolRegister"
    {
        bail!(
            "Config does not match example packet schema: expected [UnSignedInt32, SignedInt16, 8BitBoolRegister]"
        );
    }

    let packet_counter: u32 = 1;
    let angle_raw: i16 = 123;
    let status_flags: u8 = 0b0000_0001;

    let mut packet = Vec::with_capacity(7);
    packet.extend_from_slice(&packet_counter.to_be_bytes());
    packet.extend_from_slice(&angle_raw.to_be_bytes());
    packet.push(status_flags);
    Ok(packet)
}

fn target_ip_from_config(ip: &str) -> &str {
    match ip {
        "0.0.0.0" | "::" | "" => "127.0.0.1",
        _ => ip,
    }
}

async fn send_example_packet(config: &UdpChannels) -> Result<()> {
    let Some(port) = config.ports.first() else {
        bail!("Configuration has no ports")
    };

    let packet = packet_for_example_config(port)?;
    let target_ip = target_ip_from_config(&config.ip);
    let target = format!("{}:{}", target_ip, port.numport);

    let socket = UdpSocket::bind("0.0.0.0:0")
        .await
        .context("Failed to bind ephemeral UDP socket")?;
    let sent = socket
        .send_to(&packet, &target)
        .await
        .with_context(|| format!("Failed to send example packet to {target}"))?;

    info!(
        bytes = sent,
        destination = target,
        channel = port.channel,
        "Example packet sent"
    );
    Ok(())
}

fn read_runtime_config(config_path: &str) -> Result<crate::config::UdpChannels> {
    info!(file = config_path, "Loading configuration");
    let config_content = std::fs::read_to_string(config_path)
        .with_context(|| format!("Failed to read config file {config_path}"))?;

    load_config(&config_content).context("Failed to parse config XML")
}

/// Client ID for the MQTT connection.
///
/// The random suffix gives every pod its own ID, so a rolling update cannot
/// leave two replicas fighting over a single broker session. Publish-only
/// clients create no queues on the broker, so there is no session state to
/// orphan.
fn mqtt_client_id() -> String {
    let suffix = RandomState::new().build_hasher().finish();
    format!("zero-fiber-optics-{suffix:016x}")
}

/// Log what the process is about to connect to.
///
/// The `topic=` field makes a wrong config file or a wrong prefix obvious in the
/// first lines of the logs, rather than only being visible on the broker.
fn log_startup_config(config: &UdpChannels, app_config: &AppConfig, client_id: &str) {
    info!(
        address = config.ip,
        ports = config.ports.len(),
        "UDP config"
    );
    for port in &config.ports {
        info!(
            port = port.numport,
            channel = port.channel,
            mode = port.mode.as_deref(),
            frequency = port.frequency,
            variables = port.variables.len(),
            expected_bytes = crate::parser::expected_packet_len(port),
            topic = format!("{}/{}", app_config.mqtt_prefix, port.channel),
            "Port config"
        );
    }
    info!(
        broker = format!("{}:{}", app_config.mqtt_host, app_config.mqtt_port),
        prefix = app_config.mqtt_prefix,
        client_id,
        "MQTT target"
    );
    if let Some((username, _)) = app_config.credentials() {
        info!(username, "MQTT credentials configured");
    } else {
        info!("MQTT credentials not configured, connecting anonymously");
    }
}

fn create_mqtt_handler(
    app_config: &AppConfig,
    client_id: &str,
) -> (Arc<MqttHandler>, MqttConnection) {
    info!(
        broker = format!("{}:{}", app_config.mqtt_host, app_config.mqtt_port),
        "Connecting to MQTT"
    );
    let (mqtt_handler, connection) = MqttHandler::new(
        &app_config.mqtt_host,
        app_config.mqtt_port,
        client_id,
        &app_config.mqtt_prefix,
        app_config.credentials(),
    );
    (Arc::new(mqtt_handler), connection)
}

fn spawn_udp_listener_task(
    addr: SocketAddr,
    port_num: u16,
    packet_tx: Sender<Vec<u8>>,
    metrics: Arc<PortMetrics>,
) -> JoinHandle<()> {
    tokio::spawn(async move {
        info!(address = %addr, "Binding UDP listener");
        let socket = match UdpSocket::bind(addr).await {
            Ok(s) => s,
            Err(e) => {
                error!(address = %addr, error = %e, "UDP bind failed");
                return;
            }
        };

        let mut buf = vec![0u8; 65535];
        loop {
            match socket.recv_from(&mut buf).await {
                Ok((amt, src)) => {
                    metrics.incr_received();
                    if metrics.mark_first_packet() {
                        info!(port = port_num, bytes = amt, source = %src, "First packet received");
                    }
                    debug!(port = port_num, bytes = amt, source = %src, "Datagram received");

                    // Never block on the hand-off. An awaited send would park this
                    // task as soon as the parser falls behind, and the kernel would
                    // then drop every datagram on a socket nobody is reading.
                    // Reserve before copying: `try_send` allocates and copies the
                    // datagram before discovering the queue is full, which is the
                    // hot path precisely while the parser is stalled.
                    match packet_tx.try_reserve() {
                        Ok(permit) => permit.send(buf[..amt].to_vec()),
                        Err(TrySendError::Full(())) => {
                            let dropped = metrics.incr_queue_dropped();
                            if should_log_repeated(dropped) {
                                warn!(
                                    port = port_num,
                                    dropped, "Parser queue full, packet dropped"
                                );
                            }
                        }
                        Err(TrySendError::Closed(())) => {
                            error!(port = port_num, "Parser task gone, listener stopped");
                            break;
                        }
                    }
                }
                Err(e) => {
                    error!(port = port_num, error = %e, "UDP receive failed");
                    tokio::time::sleep(Duration::from_millis(500)).await;
                }
            }
        }
    })
}

fn spawn_parser_task(
    packet_rx: Receiver<Vec<u8>>,
    port_config: crate::config::Port,
    layout: Layout,
    mqtt_handler: Arc<MqttHandler>,
    topic_map: Arc<TopicMap>,
    metrics: Arc<PortMetrics>,
) -> JoinHandle<()> {
    tokio::spawn(async move {
        let channel = layout.channel.clone();
        let packet_stream = ReceiverStream::new(packet_rx);
        let mut variable_stream = crate::parser::parse_packet_stream(
            packet_stream,
            &port_config,
            &layout,
            metrics.clone(),
        );

        while let Some(parsed) = variable_stream.next().await {
            // parse_packet_stream has already logged and counted an error.
            let Ok(vars) = parsed else { continue };

            // A failed publish drops this packet. mqtt.rs logs the reason; the
            // counters below attribute the loss to this port.
            match mqtt_handler.publish(&channel, &vars, &topic_map).await {
                Ok(()) => {
                    metrics.incr_enqueued();
                }
                Err(PublishError::Timeout) => {
                    metrics.incr_publish_timeouts();
                }
                Err(_) => {
                    metrics.incr_publish_errors();
                }
            }
        }
    })
}

/// Counters for each configured UDP port, keyed by port number.
type PortMetricsByPort = Vec<(u16, Arc<PortMetrics>)>;

/// Spawn a UDP listener and parser task per configured port.
///
/// Returns the handles that keep the process alive, plus each port's counters
/// for the watchdog.
fn spawn_port_tasks(
    ports: Vec<crate::config::Port>,
    mqtt_handler: &Arc<MqttHandler>,
    topic_map: &Arc<TopicMap>,
) -> (Vec<JoinHandle<()>>, PortMetricsByPort) {
    let mut per_port_metrics = Vec::new();
    let handles: Vec<JoinHandle<()>> = ports
        .into_iter()
        .filter_map(|port_config| {
            let layout = Layout::from_port(&port_config);
            let addr_str = format!("0.0.0.0:{}", port_config.numport);
            let addr: SocketAddr = match addr_str.parse() {
                Ok(a) => a,
                Err(e) => {
                    error!(address = addr_str, error = %e, "Invalid address");
                    return None;
                }
            };

            let metrics = PortMetrics::new();
            per_port_metrics.push((port_config.numport, metrics.clone()));

            let (packet_tx, packet_rx) = tokio::sync::mpsc::channel::<Vec<u8>>(256);
            let listener =
                spawn_udp_listener_task(addr, port_config.numport, packet_tx, metrics.clone());
            let parser = spawn_parser_task(
                packet_rx,
                port_config,
                layout,
                mqtt_handler.clone(),
                topic_map.clone(),
                metrics,
            );

            Some([listener, parser])
        })
        .flatten()
        .collect();

    (handles, per_port_metrics)
}

/// Warn when a port stops receiving packets, and report counters periodically.
///
/// The missing signal during the outage: the process had stopped reading its
/// socket entirely, and nothing in the logs said so.
fn spawn_watchdog_task(ports: PortMetricsByPort, mqtt_metrics: Arc<MqttMetrics>) -> JoinHandle<()> {
    tokio::spawn(async move {
        let mut ticker = tokio::time::interval(WATCHDOG_INTERVAL);
        // The first tick of an interval completes immediately.
        ticker.tick().await;

        let mut last_received: HashMap<u16, u64> = ports
            .iter()
            .map(|(port_num, metrics)| (*port_num, metrics.received()))
            .collect();
        let mut ticks = 0u32;

        loop {
            ticker.tick().await;

            for (port_num, metrics) in &ports {
                let received = metrics.received();
                let previous = last_received.get(port_num).copied().unwrap_or(received);
                if received == previous {
                    warn!(
                        port = *port_num,
                        interval_s = WATCHDOG_INTERVAL.as_secs_f64(),
                        received,
                        "No UDP packets received"
                    );
                }
                last_received.insert(*port_num, received);
            }

            ticks += 1;
            if ticks >= SUMMARY_EVERY_TICKS {
                ticks = 0;

                for (port_num, metrics) in &ports {
                    let snapshot = metrics.snapshot();
                    info!(
                        port = *port_num,
                        received = snapshot.received,
                        enqueued = snapshot.enqueued,
                        parse_errors = snapshot.parse_errors,
                        length_mismatches = snapshot.length_mismatches,
                        queue_dropped = snapshot.queue_dropped,
                        publish_errors = snapshot.publish_errors,
                        publish_timeouts = snapshot.publish_timeouts,
                        "Port counters"
                    );
                }

                // `enqueued` counts requests handed to the event loop; `acked`
                // counts PUBACKs from the broker. Enqueued pulling ahead of acked
                // is the signature of a broker that has stopped acknowledging.
                let snapshot = mqtt_metrics.snapshot();
                info!(
                    connects = snapshot.connects,
                    reconnects = snapshot.reconnects,
                    enqueued = snapshot.enqueued,
                    acked = snapshot.acked,
                    publish_errors = snapshot.publish_errors,
                    publish_timeouts = snapshot.publish_timeouts,
                    "MQTT counters"
                );
            }
        }
    })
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

async fn await_tasks(handles: Vec<JoinHandle<()>>) {
    let mut join_set = JoinSet::new();
    for handle in handles {
        join_set.spawn(async move {
            if let Err(e) = handle.await {
                error!(error = %e, "Task failed");
            }
        });
    }

    while let Some(result) = join_set.join_next().await {
        if let Err(e) = result {
            error!(error = %e, "Task monitor failed");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A port nothing listens on, so every connection attempt is refused.
    fn closed_port() -> u16 {
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        listener.local_addr().unwrap().port()
    }

    #[tokio::test(start_paused = true)]
    async fn a_broker_outage_does_not_end_the_adapter() {
        let ports = vec![Port {
            numport: 0,
            channel: "test".to_string(),
            frequency: None,
            mode: None,
            variables: Vec::new(),
        }];
        let app_config = AppConfig {
            mqtt_host: "127.0.0.1".to_string(),
            mqtt_port: closed_port(),
            mqtt_prefix: "telemetry".to_string(),
            mqtt_username: None,
            mqtt_password: None,
        };
        let path = std::env::temp_dir().join(format!("adapter-outage-{}", std::process::id()));
        let readiness = Readiness::new(&path, "mqtt: connecting");

        // Longer than the old 15 minute not-ready exit.
        let outage = Duration::from_mins(20);
        let adapter =
            tokio::time::timeout(outage, run_adapter(ports, &app_config, "test", readiness));

        assert!(
            adapter.await.is_err(),
            "the adapter ended during the outage"
        );
        let status = std::fs::read_to_string(&path).unwrap();
        assert!(status.starts_with("not ready: mqtt: "), "{status}");
        assert!(status.contains("Connection refused"), "{status}");
    }
}

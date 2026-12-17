use std::backtrace::{Backtrace, BacktraceStatus};
use std::future;
use std::io::IsTerminal;
use std::net::SocketAddr;
use std::path::{Path, PathBuf};
use std::process::ExitCode;
use std::sync::Arc;
use std::time::Duration;

use anyhow::{Context, Result, bail};
use clap::Parser;
use rumqttc::{AsyncClient, MqttOptions};
use std::io::Error;
use tokio::net::TcpListener;
use tokio::sync::oneshot;
use tokio::task::JoinHandle;
use tracing::{error, info, warn};
use tracing_subscriber::EnvFilter;
use tracing_subscriber::filter::LevelFilter;

#[cfg(unix)]
use tokio::signal::unix::{SignalKind, signal};
use zero_mqtt_graphql::api_model::Api;
use zero_mqtt_graphql::asyncapi::load_specs;
use zero_mqtt_graphql::cache::{TopicCache, spawn_eviction};
use zero_mqtt_graphql::config::AppConfig;
use zero_mqtt_graphql::graphql::{Mutations, build_schema, schema_sdl};
use zero_mqtt_graphql::http::router;
use zero_mqtt_graphql::mqtt::{MqttConnection, MqttSubscriber};

/// A spawned MQTT subscriber task paired with a receiver that fires when
/// the task exits.
type MqttTask = (JoinHandle<()>, oneshot::Receiver<()>);

#[derive(Parser, Debug)]
#[command(name = "zero-mqtt-graphql")]
#[command(
    about = "MQTT-to-GraphQL bridge: consumes AsyncAPI specs, subscribes to MQTT topics, exposes live data via GraphQL"
)]
struct Cli {
    #[command(subcommand)]
    command: Option<Command>,

    /// Directory containing AsyncAPI 3.0.0 JSON spec files
    #[arg(long, default_value = "specs", global = true)]
    spec_dir: String,
}

#[derive(Debug, clap::Subcommand, PartialEq)]
enum Command {
    /// Serve the GraphQL API (default)
    Serve,
    /// Listen to MQTT and log schema mismatches without starting the GraphQL server
    Listen,
    /// Validate AsyncAPI specs and sanitized GraphQL names without starting the server
    Validate,
    /// Write the GraphQL schema SDL to a file without starting the server
    GenerateSchema {
        /// File to write the SDL to
        output_file: PathBuf,
    },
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
    let config = AppConfig::load()?;
    let command = cli.command.unwrap_or(Command::Serve);
    let api = load_specs(&cli.spec_dir, command != Command::Validate)?;

    if api.is_empty() {
        info!(
            spec_dir = cli.spec_dir,
            "No queryable or settable topics in the spec directory"
        );
    }

    match command {
        Command::Validate => validate_command(&api, offline_mutations(&config).as_ref())?,
        Command::GenerateSchema { output_file } => {
            export_sdl(&api, offline_mutations(&config).as_ref(), &output_file)?;
        }
        Command::Listen => run_listen_only(&api, config).await?,
        Command::Serve => run_serve(config, &api).await?,
    }
    Ok(())
}

/// Mutations publishing through `client`, or `None` unless enabled in config.
fn mutations(config: &AppConfig, client: AsyncClient) -> Option<Mutations> {
    if !config.enable_mutations {
        return None;
    }
    warn!("Mutations are enabled: GraphQL clients can publish to Receive Topics");
    Some(Mutations {
        publisher: Arc::new(client),
        timeout: Duration::from_secs(config.mutation_timeout_secs),
    })
}

/// Mutations for commands that only build the schema: their client is never
/// connected, so publishing fails.
fn offline_mutations(config: &AppConfig) -> Option<Mutations> {
    let options = MqttOptions::new("zero-mqtt-graphql-offline", "localhost", 1883);
    mutations(config, AsyncClient::new(options, 1).0)
}

/// Strict validation for the `validate` subcommand: a missing or malformed
/// metadata file must fail so CI catches it (serve/listen stay lenient).
fn validate_command(api: &Api, mutations: Option<&Mutations>) -> Result<()> {
    info!("Validating the GraphQL schema");

    let cache = Arc::new(TopicCache::new());

    let _schema = build_schema(api, &cache, mutations)?;

    info!("GraphQL schema validated");
    Ok(())
}

/// Serve mode: expose the loaded specs as a GraphQL API backed by live MQTT
/// values, until Ctrl-C or an unexpected MQTT subscriber death (an error, so
/// the process exits non-zero and Kubernetes restarts it).
async fn run_serve(config: AppConfig, api: &Api) -> Result<()> {
    let cache = Arc::new(TopicCache::with_ttl(config.default_ttl_secs, api.ttl_map()));
    spawn_eviction(cache.clone());

    let (mut mqtt, client) = spawn_mqtt_subscriber(&config, api, &cache)?.unzip();
    let mutations = client.and_then(|client| mutations(&config, client));

    let schema = build_schema(api, &cache, mutations.as_ref())?;
    let addr = SocketAddr::from(([0, 0, 0, 0], config.listen_port));
    info!(address = %addr, "Listening");
    let listener = TcpListener::bind(addr).await?;

    let server = axum::serve(listener, router(schema)).with_graceful_shutdown(shutdown_signal());

    // `?` propagates a server error straight out of serve mode; otherwise
    // we only learn whether the MQTT subscriber died before the server.
    let mqtt_died = tokio::select! {
        result = server => { result?; false }
        () = mqtt_exit(&mut mqtt) => true,
    };

    match mqtt {
        Some((handle, _)) if mqtt_died => {
            report_mqtt_subscriber_death(handle).await;
            bail!("MQTT subscriber stopped");
        }
        Some((handle, _)) => reap_mqtt_subscriber(handle).await,
        None => {}
    }

    info!("Shutdown complete");
    Ok(())
}

async fn shutdown_signal() {
    let ctrl_c = tokio::signal::ctrl_c();

    #[cfg(unix)]
    let terminate = async {
        signal(SignalKind::terminate())?.recv().await;
        Ok(())
    };
    #[cfg(not(unix))]
    let terminate = future::pending();

    tokio::select! {
        result = ctrl_c => match result {
            Ok(()) => info!(signal = "SIGINT", "Shutting down"),
            Err(e) => {
                error!(signal = "SIGINT", error = %e, "Signal listener failed, shutting down");
            }
        },
        result = terminate => match result {
            Ok(()) => info!(signal = "SIGTERM", "Shutting down"),
            Err(e@Error {..}) => {
                error!(signal = "SIGTERM", error = %e, "Signal listener failed, shutting down");
            }
        },
    }
}

/// Subscribe the MQTT subscriber to every concrete topic and group pattern.
///
/// Returns `None` without touching MQTT when there is nothing to subscribe
/// to and Mutations are off; otherwise the returned receiver fires once the
/// subscriber exits, and the client publishes over its connection.
fn spawn_mqtt_subscriber(
    config: &AppConfig,
    api: &Api,
    cache: &Arc<TopicCache>,
) -> Result<Option<(MqttTask, AsyncClient)>> {
    let mqtt_topics: Vec<String> = api.subscribe_topics();
    if mqtt_topics.is_empty() && !config.enable_mutations {
        info!("No MQTT topics to subscribe to");
        return Ok(None);
    }

    let connection = MqttConnection {
        host: &config.mqtt_host,
        port: config.mqtt_port,
        username: config.mqtt_username.as_deref(),
        password: config.mqtt_password.as_deref(),
    };
    let mut sub =
        MqttSubscriber::new_with_mode(&connection, cache.clone(), false, api.validators())?;
    sub.set_pending_subscriptions(&mqtt_topics);
    let client = sub.client();
    Ok(Some((spawn_subscriber(sub), client)))
}

/// Spawn a prepared subscriber, returning its task handle plus its exit
/// signal.
fn spawn_subscriber(sub: MqttSubscriber) -> MqttTask {
    let (dead_tx, dead_rx) = oneshot::channel::<()>();
    let handle = tokio::spawn(async move {
        sub.run().await;
        let _ = dead_tx.send(());
    });
    (handle, dead_rx)
}

/// Resolves once the MQTT subscriber exits; never resolves when none was
/// spawned.
async fn mqtt_exit(mqtt: &mut Option<MqttTask>) {
    match mqtt {
        Some((_, dead_rx)) => {
            let _ = dead_rx.await;
        }
        None => future::pending().await,
    }
}

/// Await an MQTT subscriber that died on its own — aborting it first when
/// it is still running — and report how it ended.
async fn report_mqtt_subscriber_death(handle: JoinHandle<()>) {
    if !handle.is_finished() {
        handle.abort();
    }
    match handle.await {
        Err(e) if e.is_panic() => {
            error!(error = %e, "MQTT subscriber panicked — shutting down");
        }
        Err(_) => error!("MQTT subscriber task cancelled unexpectedly — shutting down"),
        Ok(()) => error!("MQTT subscriber task exited unexpectedly — shutting down"),
    }
}

/// Abort an MQTT subscriber task and await its end after a deliberate
/// shutdown.
async fn reap_mqtt_subscriber(handle: JoinHandle<()>) {
    handle.abort();
    match handle.await {
        Err(e) if e.is_cancelled() => info!("MQTT subscriber task cancelled"),
        Ok(()) => info!("MQTT subscriber task exited"),
        Err(e) => error!(error = %e, "MQTT subscriber task panicked"),
    }
}

async fn run_listen_only(api: &Api, config: AppConfig) -> Result<()> {
    info!("Running in listen-only mode — validating payloads, not serving GraphQL");

    let cache = Arc::new(TopicCache::new());
    let mqtt_topics: Vec<String> = api.subscribe_topics();

    let connection = MqttConnection {
        host: &config.mqtt_host,
        port: config.mqtt_port,
        username: config.mqtt_username.as_deref(),
        password: config.mqtt_password.as_deref(),
    };
    let mut sub = MqttSubscriber::new_with_mode(&connection, cache, true, api.validators())?;
    sub.set_pending_subscriptions(&mqtt_topics);

    let (handle, dead_rx) = spawn_subscriber(sub);

    let interrupted = tokio::select! {
        () = shutdown_signal() => true,
        _ = dead_rx => false,
    };

    if !interrupted {
        report_mqtt_subscriber_death(handle).await;
        bail!("MQTT subscriber stopped");
    }
    info!("Shutting down listen-only mode");
    reap_mqtt_subscriber(handle).await;

    info!("Shutdown complete");
    Ok(())
}

/// Write the schema SDL to `output_file`.
///
/// Used by the `generate-schema` subcommand so the SDL can be exported for
/// client codegen without starting the server.
fn export_sdl(api: &Api, mutations: Option<&Mutations>, output_file: &Path) -> Result<()> {
    info!("Exporting the GraphQL schema SDL");

    let cache = Arc::new(TopicCache::new());
    let schema = build_schema(api, &cache, mutations)?;
    let sdl = schema_sdl(&schema);
    std::fs::write(output_file, &sdl)
        .with_context(|| format!("writing schema to '{}'", output_file.display()))?;
    info!(bytes = sdl.len(), file = %output_file.display(), "GraphQL schema written");
    Ok(())
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeMap;

    use super::*;
    use zero_mqtt_graphql::{
        api_model::{Direction, FieldDef, FieldType, Payload, Spec, TopicDef, TopicKind},
        topic_map::TopicMap,
    };

    fn sample_api() -> Api {
        let topics = vec![TopicDef {
            topic: "test/topic".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([("x".to_string(), FieldDef::nullable(FieldType::Float))]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        Api::new(vec![
            Spec::new("test".to_string(), topics, TopicMap::new()).unwrap(),
        ])
    }

    #[test_log::test]
    fn test_export_sdl_to_file() {
        let dir = std::env::temp_dir().join("mqtt-graphql-generate-schema-test");
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("schema.graphql");

        export_sdl(&sample_api(), None, &path).unwrap();

        let sdl = std::fs::read_to_string(&path).unwrap();
        assert!(sdl.contains("type Query"), "{sdl}");
        assert!(sdl.contains("test: QueryTest\n"), "{sdl}");

        let _ = std::fs::remove_dir_all(&dir);
    }
}

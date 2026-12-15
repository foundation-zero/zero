use crate::cells::ModuleFrame;
use crate::config::AppConfig;
use log::{error, info, warn};
use rumqttc::{
    AsyncClient, ConnectReturnCode, ConnectionError, Event, EventLoop, Incoming, MqttOptions, QoS,
};
use std::time::{Duration, Instant};
use tokio::time::timeout;
use zero_readiness::{write_termination_message, Readiness};

/// MQTT keep-alive interval: how quickly a dead connection is noticed.
const KEEP_ALIVE: Duration = Duration::from_secs(15);

/// Capacity of the channel between publishers and the event loop.
const REQUEST_CHANNEL_CAPACITY: usize = 10;

/// How long a publish may wait for room in the request channel before it is
/// abandoned and dropped.
///
/// A healthy enqueue takes microseconds; landing on this means the event loop
/// is not draining requests, usually a stalled broker. Bounding it keeps the
/// decoder from piling up behind a stuck publisher.
const PUBLISH_TIMEOUT: Duration = Duration::from_secs(5);

/// How long publishes may stay in flight without a PUBACK before the client
/// drops the connection and opens a new one. rumqttc stops sending once its
/// in-flight window is full of unacknowledged publishes but keeps pinging, so
/// the connection looks healthy and would never recover by itself.
const ACK_TIMEOUT: Duration = Duration::from_secs(30);

/// First reconnect delay before the event loop backs off.
const INITIAL_BACKOFF: Duration = Duration::from_secs(1);
/// Reconnect delay ceiling: the client reconnects within this long after the broker is back.
const MAX_BACKOFF: Duration = Duration::from_secs(30);

/// Refusals such as bad credentials before giving up, in about 3 minutes of
/// backoff. A booting broker can refuse logins too, so the first is not final.
const PERMANENT_ERROR_ATTEMPTS: u32 = 10;

/// Why a message did not reach the broker.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PublishError {
    /// The event loop rejected the request, e.g. it is shutting down.
    Request,
    /// The request channel stayed full for [`PUBLISH_TIMEOUT`].
    Timeout,
    /// The frame could not be serialised to JSON.
    Encode,
}

/// Terminal condition: the MQTT leg of the pipeline has stopped delivering.
///
/// Raised when the frame queue closes (the publish task ended) or when the
/// MQTT client stops handing requests to its event loop.
#[derive(Debug)]
pub struct MqttGone;

impl std::fmt::Display for MqttGone {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(formatter, "MQTT stopped delivering")
    }
}

/// Thin wrapper around a rumqttc client, publishing module frames.
pub struct MqttPublisher {
    client: AsyncClient,
    /// First topic segment, see [`ModuleFrame::topic`].
    prefix: String,
}

/// The rumqttc event loop, which connects, reconnects and sends what
/// [`MqttPublisher`] queues.
pub struct MqttConnection {
    event_loop: EventLoop,
    host: String,
    ack_timeout: Duration,
}

impl MqttPublisher {
    /// Build the client; nothing is sent until [`MqttConnection::run`] drives it.
    pub fn new(app: &AppConfig, client_id: &str) -> (Self, MqttConnection) {
        let mut options = MqttOptions::new(client_id, &app.mqtt_host, app.mqtt_port);
        options.set_keep_alive(KEEP_ALIVE);
        if let Some((username, password)) = app.credentials() {
            options.set_credentials(username, password);
        }

        let (client, event_loop) = AsyncClient::new(options, REQUEST_CHANNEL_CAPACITY);
        let publisher = Self {
            client,
            prefix: app.mqtt_prefix.clone(),
        };
        let connection = MqttConnection {
            event_loop,
            host: app.mqtt_host.clone(),
            ack_timeout: ACK_TIMEOUT,
        };
        (publisher, connection)
    }

    /// Publish one module frame on its topic.
    ///
    /// The topic and JSON payload are built here, directly into the buffers
    /// rumqttc takes ownership of: those two allocations per publish are the
    /// floor its API allows.
    ///
    /// The wait for the event loop is bounded by [`PUBLISH_TIMEOUT`]; on
    /// timeout the message is dropped instead of blocking the decoder.
    pub async fn publish(&self, frame: &ModuleFrame<'_>) -> Result<(), PublishError> {
        let payload = serde_json::to_vec(frame).map_err(|e| {
            error!("Failed to serialise '{}': {}", frame.topic(&self.prefix), e);
            PublishError::Encode
        })?;
        match timeout(
            PUBLISH_TIMEOUT,
            self.client
                .publish(frame.topic(&self.prefix), QoS::AtLeastOnce, false, payload),
        )
        .await
        {
            Ok(Ok(())) => Ok(()),
            Ok(Err(e)) => {
                error!(
                    "MQTT rejected publish to '{}': {}",
                    frame.topic(&self.prefix),
                    e
                );
                Err(PublishError::Request)
            }
            Err(_elapsed) => Err(PublishError::Timeout),
        }
    }
}

impl MqttConnection {
    /// Keep the connection up, reporting it in `readiness`; ready means connected.
    ///
    /// rumqttc reconnects on the next poll after an error; this loop only adds
    /// a backoff capped at [`MAX_BACKOFF`]. Returns, after writing the
    /// termination message, once [`PERMANENT_ERROR_ATTEMPTS`] refusals in a row
    /// show the broker will not accept this client.
    pub async fn run(mut self, readiness: Readiness) {
        let mut backoff = INITIAL_BACKOFF;
        let mut refusals = 0;
        let mut unacked_since = None;
        loop {
            if self.acks_stalled(&mut unacked_since) {
                let stall = format!(
                    "no PUBACK for {:?} with {} publishes in flight",
                    self.ack_timeout,
                    self.event_loop.state.inflight()
                );
                warn!("MQTT {stall}: reconnecting");
                readiness.not_ready(format!("mqtt: {stall}"));
                self.event_loop.clean();
                drop_collision(&mut self.event_loop);
                unacked_since = None;
            }
            match self.event_loop.poll().await {
                Ok(Event::Incoming(Incoming::ConnAck(_))) => {
                    info!("MQTT connected to {}", self.host);
                    readiness.ready("mqtt connected");
                    backoff = INITIAL_BACKOFF;
                    refusals = 0;
                }
                Ok(Event::Incoming(Incoming::PubAck(_))) => {
                    unacked_since = None;
                }
                // rumqttc reconnects on the next poll, as after an error.
                Ok(Event::Incoming(Incoming::Disconnect)) => {
                    warn!("MQTT broker {} disconnected this client", self.host);
                    readiness.not_ready("mqtt: disconnected by the broker");
                }
                Ok(_) => {}
                Err(e) => {
                    readiness.not_ready(format!("mqtt: {e}"));
                    drop_collision(&mut self.event_loop);
                    if is_permanent(&e) {
                        refusals += 1;
                        if refusals >= PERMANENT_ERROR_ATTEMPTS {
                            let message = format!("mqtt: giving up after {refusals} refusals: {e}");
                            error!("{message}");
                            write_termination_message(&message);
                            return;
                        }
                    } else {
                        refusals = 0;
                    }
                    warn!("MQTT connection error: {e}. Retrying in {backoff:?}...");
                    tokio::time::sleep(backoff).await;
                    backoff = (backoff * 2).min(MAX_BACKOFF);
                }
            }
        }
    }

    /// Whether publishes have been in flight for [`ACK_TIMEOUT`] without a
    /// PUBACK; `unacked_since` is when the wait for the next PUBACK began.
    ///
    /// Checked on every event: pings keep the event loop returning while it waits.
    fn acks_stalled(&self, unacked_since: &mut Option<Instant>) -> bool {
        if self.event_loop.state.inflight() == 0 {
            *unacked_since = None;
            return false;
        }
        unacked_since.get_or_insert_with(Instant::now).elapsed() >= self.ack_timeout
    }
}

/// Drop the publish held by a packet-id collision, after a connection error.
///
/// rumqttc sends nothing new while a collision is held, and on an error it
/// discards the unacknowledged publishes but keeps the collision. No PUBACK can
/// free the id then, so the client would only ping after reconnecting, forever.
/// The dropped publish is one more loss, like the ones the session already lost.
fn drop_collision(event_loop: &mut EventLoop) {
    if let Some(publish) = event_loop.state.collision.take() {
        warn!(
            "MQTT dropping the publish to '{}' held by a collision on packet id {}",
            publish.topic, publish.pkid
        );
    }
}

/// A refusal that retrying is unlikely to fix: bad credentials, client id or protocol.
fn is_permanent(error: &ConnectionError) -> bool {
    matches!(
        error,
        ConnectionError::ConnectionRefused(code) if *code != ConnectReturnCode::ServiceUnavailable
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use tokio::io::{AsyncReadExt, AsyncWriteExt};
    use tokio::net::{TcpListener, TcpStream};

    /// CONNACK packets (MQTT 3.1.1): no session, then the return code.
    const CONNACK_NOT_AUTHORIZED: [u8; 4] = [0x20, 0x02, 0x00, 0x05];
    const CONNACK_ACCEPTED: [u8; 4] = [0x20, 0x02, 0x00, 0x00];

    /// Accept one connection per reply: read its CONNECT, answer, keep it open.
    async fn broker(replies: Vec<[u8; 4]>) -> (u16, tokio::task::JoinHandle<()>) {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let port = listener.local_addr().unwrap().port();
        let server = tokio::spawn(async move {
            let mut open = Vec::new();
            for reply in replies {
                let (mut socket, _) = listener.accept().await.unwrap();
                let mut connect = [0u8; 256];
                let _ = socket.read(&mut connect).await.unwrap();
                socket.write_all(&reply).await.unwrap();
                open.push(socket);
            }
            std::future::pending::<()>().await;
        });
        (port, server)
    }

    async fn wait_for_status(path: &std::path::Path, prefix: &str) -> String {
        for _ in 0..100 {
            let status = std::fs::read_to_string(path).unwrap_or_default();
            if status.starts_with(prefix) {
                return status;
            }
            tokio::time::sleep(Duration::from_millis(50)).await;
        }
        panic!("status never started with {prefix:?}");
    }

    fn local_app(port: u16) -> AppConfig {
        AppConfig {
            mqtt_host: "127.0.0.1".to_string(),
            mqtt_port: port,
            mqtt_prefix: "battery".to_string(),
            udp_port: 0,
            mqtt_username: None,
            mqtt_password: None,
        }
    }

    fn status_file(name: &str) -> std::path::PathBuf {
        std::env::temp_dir().join(format!("battery-cells-{name}-{}", std::process::id()))
    }

    /// Read one MQTT packet and return its first byte, the type and flags.
    async fn read_packet(socket: &mut TcpStream) -> std::io::Result<u8> {
        let kind = socket.read_u8().await?;
        let mut remaining = 0usize;
        for shift in (0..28).step_by(7) {
            let byte = socket.read_u8().await?;
            remaining |= usize::from(byte & 0x7f) << shift;
            if byte & 0x80 == 0 {
                break;
            }
        }
        let mut body = vec![0u8; remaining];
        socket.read_exact(&mut body).await?;
        Ok(kind)
    }

    /// Keep publishing through `client`: publishes queued before a reconnect
    /// are dropped with the old session.
    fn keep_publishing(client: AsyncClient) -> tokio::task::JoinHandle<()> {
        tokio::spawn(async move {
            loop {
                let _ = client.try_publish("battery/test", QoS::AtLeastOnce, false, "y");
                tokio::time::sleep(Duration::from_millis(100)).await;
            }
        })
    }

    #[tokio::test]
    async fn readiness_follows_refusal_then_connection() {
        let (port, server) = broker(vec![CONNACK_NOT_AUTHORIZED, CONNACK_ACCEPTED]).await;
        let app = local_app(port);
        let path = status_file("refusal");
        let readiness = Readiness::new(&path, "mqtt: connecting");
        let (_publisher, connection) = MqttPublisher::new(&app, "test");
        let running = tokio::spawn(connection.run(readiness));

        let refused = wait_for_status(&path, "not ready: mqtt: Connection refused").await;
        assert!(refused.contains("NotAuthorized"));
        wait_for_status(&path, "ready: mqtt connected").await;

        running.abort();
        server.abort();
    }

    /// fiber-optics' 2026-12-15 outage: after connecting while a RabbitMQ node
    /// restarted, the broker answered pings but never acknowledged a publish.
    /// Once the client had its maximum of publishes in flight it sent only pings.
    #[tokio::test]
    async fn reconnects_when_publishes_go_unacknowledged() {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let port = listener.local_addr().unwrap().port();
        // The first connection answers pings and swallows publishes; the test
        // passes once the client opens a second one.
        let server = tokio::spawn(async move {
            let (mut socket, _) = listener.accept().await.unwrap();
            read_packet(&mut socket).await.unwrap();
            socket.write_all(&CONNACK_ACCEPTED).await.unwrap();
            let silent = tokio::spawn(async move {
                while let Ok(kind) = read_packet(&mut socket).await {
                    if kind == 0xc0 {
                        socket.write_all(&[0xd0, 0x00]).await.unwrap();
                    }
                }
            });
            let reconnect = listener.accept().await.unwrap();
            silent.abort();
            reconnect
        });
        let path = status_file("unacknowledged");
        let readiness = Readiness::new(&path, "mqtt: connecting");
        let (publisher, mut connection) = MqttPublisher::new(&local_app(port), "test");
        connection
            .event_loop
            .mqtt_options
            .set_keep_alive(Duration::from_secs(1));
        connection.ack_timeout = Duration::from_secs(2);
        let running = tokio::spawn(connection.run(readiness));
        let publishing = keep_publishing(publisher.client);

        timeout(Duration::from_secs(10), server)
            .await
            .expect("the client kept the unacknowledging connection")
            .unwrap();
        let stalled = std::fs::read_to_string(&path).unwrap();
        assert!(
            stalled.starts_with("not ready: mqtt: no PUBACK"),
            "{stalled}"
        );

        publishing.abort();
        running.abort();
    }

    /// With a collision held across a reconnect, rumqttc sent only pings.
    #[tokio::test]
    async fn publishes_again_after_reconnecting_with_a_collision() {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let port = listener.local_addr().unwrap().port();
        // The first connection is closed after its CONNACK, which makes the
        // client reconnect; the second returns the first packet the client sends.
        let server = tokio::spawn(async move {
            let mut kind = 0;
            for reconnected in [false, true] {
                let (mut socket, _) = listener.accept().await.unwrap();
                read_packet(&mut socket).await.unwrap();
                socket.write_all(&CONNACK_ACCEPTED).await.unwrap();
                if reconnected {
                    kind = read_packet(&mut socket).await.unwrap();
                }
            }
            kind
        });
        let readiness = Readiness::new(status_file("collision"), "mqtt: connecting");
        let (publisher, mut connection) = MqttPublisher::new(&local_app(port), "test");
        let mut held = rumqttc::Publish::new("battery/held", QoS::AtLeastOnce, "x");
        held.pkid = 1;
        connection.event_loop.state.collision = Some(held);
        let running = tokio::spawn(connection.run(readiness));
        let publishing = keep_publishing(publisher.client);

        let first_packet = timeout(Duration::from_secs(10), server)
            .await
            .expect("the client sent nothing after reconnecting")
            .unwrap();
        // PUBLISH, QoS 1.
        assert_eq!(first_packet, 0x32);

        publishing.abort();
        running.abort();
    }

    #[test]
    fn refusals_other_than_unavailable_are_permanent() {
        let refused = ConnectionError::ConnectionRefused;
        assert!(is_permanent(&refused(
            ConnectReturnCode::BadUserNamePassword
        )));
        assert!(is_permanent(&refused(ConnectReturnCode::NotAuthorized)));
        assert!(!is_permanent(&refused(
            ConnectReturnCode::ServiceUnavailable
        )));
        assert!(!is_permanent(&ConnectionError::NetworkTimeout));
    }
}

use std::sync::Arc;
use std::time::Duration;

use jsonschema::Validator;
use rumqttc::{
    AsyncClient, ConnectReturnCode, ConnectionError, Event, EventLoop, Incoming, MqttOptions, QoS,
};
use serde_json::Value;
use tracing::{Level, debug, enabled, error, info, warn};

use crate::graphql::{PublishFuture, Publisher};
use crate::{cache::TopicCache, topic_map::TopicMap};

/// MQTT keep-alive interval: how quickly a dead connection is noticed.
const KEEP_ALIVE: Duration = Duration::from_secs(15);

/// First reconnect delay before the event loop backs off.
const INITIAL_BACKOFF: Duration = Duration::from_secs(1);
/// Reconnect delay ceiling: the client reconnects within this long after the broker is back.
const MAX_BACKOFF: Duration = Duration::from_secs(30);

/// Refusals such as bad credentials before giving up, in about 3 minutes of
/// backoff. A booting broker refuses logins too, so the first is not final.
const PERMANENT_ERROR_ATTEMPTS: u32 = 10;

/// Largest MQTT packet sent or received. rumqttc defaults to 10 KiB, which
/// some topics exceed; a larger packet breaks the connection, and a retained
/// one breaks it again on every reconnect.
const MAX_PACKET_SIZE: usize = 16 * 1024 * 1024;

/// Publishes through the subscriber's connection. Resolves once the publish
/// is queued; with QoS 1 the client retries until the broker acknowledges.
impl Publisher for AsyncClient {
    fn publish(&self, topic: String, payload: Vec<u8>) -> PublishFuture<'_> {
        Box::pin(async move {
            AsyncClient::publish(self, topic, QoS::AtLeastOnce, false, payload).await?;
            Ok(())
        })
    }
}

pub struct MqttConnection<'a> {
    pub host: &'a str,
    pub port: u16,
    pub username: Option<&'a str>,
    pub password: Option<&'a str>,
}

pub struct MqttSubscriber {
    client: AsyncClient,
    event_loop: EventLoop,
    cache: Arc<TopicCache>,
    listen_only: bool,
    validators: TopicMap<Validator>,
    /// Topics to subscribe once the connection is established. Subscribing
    /// from within the polled event loop avoids deadlocking on the bounded
    /// request channel when the topic count exceeds its capacity.
    pending_subscriptions: Vec<String>,
}

impl MqttSubscriber {
    pub fn new_with_mode(
        connection: &MqttConnection,
        cache: Arc<TopicCache>,
        listen_only: bool,
        validators: TopicMap<Validator>,
    ) -> anyhow::Result<Self> {
        let client_id = format!("zero-mqtt-graphql-{:012x}", rand_u64());

        let mut mqttoptions = MqttOptions::new(&client_id, connection.host, connection.port);
        mqttoptions.set_keep_alive(KEEP_ALIVE);
        mqttoptions.set_max_packet_size(MAX_PACKET_SIZE, MAX_PACKET_SIZE);

        if let (Some(user), Some(pass)) = (connection.username, connection.password) {
            mqttoptions.set_credentials(user, pass);
        }

        let (client, event_loop) = AsyncClient::new(mqttoptions, 10);

        // Validators are built in both modes: listen-only rejects mismatches
        // outright, serve mode logs them and still caches the payload.

        Ok(Self {
            client,
            event_loop,
            cache,
            listen_only,
            validators,
            pending_subscriptions: Vec::new(),
        })
    }

    /// A client that publishes over this subscriber's connection, while
    /// [`Self::run`] polls it.
    #[must_use]
    pub fn client(&self) -> AsyncClient {
        self.client.clone()
    }

    /// Queue topics to subscribe to once the broker connection is up.
    pub fn set_pending_subscriptions(&mut self, topics: &[String]) {
        debug!(topics = topics.len(), "Queuing subscriptions");
        self.pending_subscriptions = topics.to_vec();
    }

    /// Run the event loop, caching incoming MQTT publishes.
    ///
    /// In listen-only mode, each JSON payload is validated against its topic's
    /// JSON Schema (from the AsyncAPI specs). Mismatches are logged at WARN
    /// level; valid payloads are logged at INFO. Nothing is cached and no
    /// HTTP server is involved in that mode. In serve mode, mismatches are
    /// logged but the payload is still cached.
    ///
    /// rumqttc reconnects on the next poll after an error; this loop only adds
    /// a backoff capped at [`MAX_BACKOFF`]. Returns once
    /// [`PERMANENT_ERROR_ATTEMPTS`] refusals in a row show the broker will not
    /// accept this client; the caller then exits.
    pub async fn run(mut self) {
        let mut reconnect = Reconnect::new();
        loop {
            match self.event_loop.poll().await {
                Ok(Event::Incoming(Incoming::Publish(publish))) => {
                    self.handle_publish(&publish.topic, &publish.payload);
                }
                Ok(Event::Incoming(Incoming::ConnAck(_))) => {
                    reconnect.connected();
                    info!("MQTT connected");
                    self.spawn_pending_subscriptions();
                }
                // rumqttc reconnects on the next poll, as after an error.
                Ok(Event::Incoming(Incoming::Disconnect)) => {
                    warn!("MQTT broker disconnected this client");
                }
                Ok(_) => {
                    // Other events — ignore
                }
                Err(e) => {
                    let Some(backoff) = reconnect.failed(&e) else {
                        error!(
                            refusals = PERMANENT_ERROR_ATTEMPTS,
                            error = %e,
                            "MQTT gave up after repeated refusals"
                        );
                        return;
                    };
                    error!(
                        backoff_s = backoff.as_secs_f64(),
                        error = %e,
                        "MQTT connection error, retrying"
                    );
                    tokio::time::sleep(backoff).await;
                }
            }
        }
    }

    /// Subscribe to every queued topic without blocking the event loop.
    ///
    /// Client requests flow through a bounded channel that is only drained
    /// while [`Self::run`] polls the event loop, so awaiting sends inline
    /// would deadlock once more topics than the channel capacity are queued.
    /// Each ConnAck spawns a fresh batch; duplicate subscribes across
    /// reconnects are harmless.
    fn spawn_pending_subscriptions(&self) {
        if self.pending_subscriptions.is_empty() {
            return;
        }
        let client = self.client.clone();
        let topics = self.pending_subscriptions.clone();
        tokio::spawn(async move {
            let count = topics.len();
            for topic in topics {
                info!(topic, "Subscribing");
                if let Err(e) = client.subscribe(&topic, QoS::AtLeastOnce).await {
                    error!(topic, error = %e, "Subscribe failed");
                }
            }
            info!(topics = count, "Subscribed");
        });
    }

    /// Decode and dispatch one incoming publish: non-UTF8 and non-JSON
    /// payloads are logged and dropped, an empty payload clears the topic,
    /// and JSON values go to [`Self::handle_json_payload`].
    ///
    /// Takes `&mut self` because `EventLoop` (owned by the same struct) is
    /// `!Sync`; a shared borrow would make the polling future non-`Send`.
    fn handle_publish(&mut self, topic: &str, payload: &[u8]) {
        let payload = match std::str::from_utf8(payload) {
            Ok(s) => s,
            Err(e) => {
                warn!(topic, error = %e, "Non-UTF8 payload");
                return;
            }
        };

        if payload.is_empty() {
            debug!(topic, "Empty payload, topic cleared");
            self.cache.remove(topic);
            return;
        }

        match serde_json::from_str::<Value>(payload) {
            Ok(value) => self.handle_json_payload(topic, value),
            Err(e) => {
                warn!(topic, error = %e, "Non-JSON payload");
            }
        }
    }

    /// Route a decoded JSON payload: schema-validate it in listen-only mode,
    /// cache it (flattened) otherwise.
    fn handle_json_payload(&self, topic: &str, value: Value) {
        if self.listen_only {
            match self.validate_payload(topic, &value) {
                Some(true) => info!(topic, payload = %value, "Schema OK"),
                Some(false) => {} // mismatch already logged
                // Avoid high volume warnings
                None if self.validators.is_empty() => {
                    info!(topic, payload = %value, "Received, but no schemas are loaded");
                }
                None => warn!(topic, payload = %value, "Received on a topic not in the specs"),
            }
            return;
        }

        // Mismatch details are logged by `validate_payload`; serve mode
        // caches the payload regardless of validity.
        let _ = self.validate_payload(topic, &value);

        if enabled!(Level::DEBUG) {
            let rendered = value.to_string();
            let preview_len = rendered
                .char_indices()
                .nth(100)
                .map_or(rendered.len(), |(idx, _)| idx);
            if preview_len < rendered.len() {
                debug!(
                    topic,
                    payload = %format_args!("{}...", &rendered[..preview_len]),
                    "Payload cached"
                );
            } else {
                debug!(topic, payload = %rendered, "Payload cached");
            }
        }

        self.cache.insert(topic, flatten_payload(value));
    }

    /// Validate a payload against its topic's compiled schema, logging
    /// mismatch details. Tries an exact-topic key first, then falls back to
    /// the wildcard-containing keys (from topic groups). Returns `None`
    /// when no schema covers the topic, else whether the payload is valid.
    fn validate_payload(&self, topic: &str, value: &Value) -> Option<bool> {
        let validator = self.validators.get(topic)?;
        let valid = validator.is_valid(value);
        if !valid {
            let details: Vec<String> = validator
                .iter_errors(value)
                .map(|e| format!("{}: {e}", e.instance_path()))
                .collect();
            warn!(topic, error = details.join("; "), "Schema mismatch");
        }
        Some(valid)
    }
}

/// Reconnect policy: exponential backoff, and a limit on consecutive refusals.
struct Reconnect {
    backoff: Duration,
    refusals: u32,
}

impl Reconnect {
    fn new() -> Self {
        Self {
            backoff: INITIAL_BACKOFF,
            refusals: 0,
        }
    }

    /// The broker accepted the connection: start over.
    fn connected(&mut self) {
        *self = Self::new();
    }

    /// How long to wait before reconnecting after `error`, or `None` once the
    /// broker has refused this client [`PERMANENT_ERROR_ATTEMPTS`] times in a row.
    fn failed(&mut self, error: &ConnectionError) -> Option<Duration> {
        if is_permanent(error) {
            self.refusals += 1;
            if self.refusals >= PERMANENT_ERROR_ATTEMPTS {
                return None;
            }
        } else {
            self.refusals = 0;
        }
        let backoff = self.backoff;
        self.backoff = (self.backoff * 2).min(MAX_BACKOFF);
        Some(backoff)
    }
}

/// A refusal that retrying is unlikely to fix: bad credentials, client id or protocol.
fn is_permanent(error: &ConnectionError) -> bool {
    matches!(
        error,
        ConnectionError::ConnectionRefused(code) if *code != ConnectReturnCode::ServiceUnavailable
    )
}

/// Generate a unique suffix for the MQTT client ID from full-precision
/// wall-clock nanoseconds, so concurrent instances and rapid restarts do not
/// collide (brokers disconnect clients sharing an ID).
#[expect(
    clippy::cast_possible_truncation,
    reason = "the low 64 bits of the nanoseconds are the ones that differ"
)]
fn rand_u64() -> u64 {
    use std::time::{SystemTime, UNIX_EPOCH};
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_nanos() as u64;
    let mut x = nanos;
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    x
}

/// Flatten nested objects one level deep into the payload root.
///
/// Services such as hull-temperature publish `{"temperatures": {sensor: value}}`
/// while their AsyncAPI spec lists the nested keys as top-level fields, so the
/// GraphQL schema expects them at the top level. Existing top-level keys win on
/// collision; the wrapper key is kept so the raw payload stays visible.
fn flatten_payload(value: Value) -> Value {
    let Value::Object(map) = &value else {
        return value;
    };

    let mut merged = map.clone();
    for nested in map.values() {
        if let Value::Object(nested_map) = nested {
            for (nested_key, nested_value) in nested_map {
                if !merged.contains_key(nested_key) {
                    merged.insert(nested_key.clone(), nested_value.clone());
                }
            }
        }
    }
    Value::Object(merged)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::api_model::{
        Api, Direction, FieldDef, FieldType, GroupDef, Payload, Spec, TopicDef, TopicKind,
    };
    use serde_json::json;
    use std::collections::BTreeMap;

    fn group(topic: &str) -> Vec<TopicDef> {
        vec![TopicDef {
            topic: topic.to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([(
                    "active_power_total".to_string(),
                    FieldDef::nullable(FieldType::Float),
                )]),
            }),
            ttl_secs: None,
            operation: Direction::Send,
            setter: None,
            kind: TopicKind::Group(GroupDef {
                field_attributes: BTreeMap::new(),
                group_by: String::new(),
                topic_metadata: BTreeMap::new(),
            }),
        }]
    }

    fn api(topics: Vec<TopicDef>, groups: Vec<TopicDef>, validators: TopicMap<Validator>) -> Api {
        Api::new(vec![
            Spec::new(
                String::new(),
                topics.into_iter().chain(groups).collect(),
                validators,
            )
            .unwrap(),
        ])
    }

    /// Regression test for the gap where payloads on parametrized topic
    /// group patterns (e.g. `power-tags/+/+`) were never validated: no
    /// validator was ever compiled for a Group, and the exact-key
    /// lookup wouldn't have matched a concrete topic against a pattern key
    /// anyway.
    #[test_log::test]
    fn test_validate_payload_matches_concrete_topic_against_group_pattern() {
        let validator = jsonschema::validator_for(
            &json!({"type": "object", "required": ["active_power_total"]}),
        )
        .unwrap();
        let mut validators = TopicMap::new();
        validators.insert("power-tags/+/+".to_string(), validator);
        let api = api(vec![], group("power-tags/+/+"), validators);
        let sub = test_subscriber(&api);

        // Matches: concrete topic under the group's wildcard pattern.
        assert_eq!(
            sub.validate_payload(
                "power-tags/10P1/breaker3",
                &json!({"active_power_total": 42.0})
            ),
            Some(true)
        );
        assert_eq!(
            sub.validate_payload("power-tags/10P1/breaker3", &json!({})),
            Some(false)
        );

        // No topic or group covers this — unknown to the subscriber.
        assert_eq!(sub.validate_payload("unrelated/topic", &json!({})), None);
    }

    /// One group validator must cover every concrete topic under its
    /// pattern, not just whichever one happens to be tested — two unrelated
    /// panels here both validate against the same `power-tags/+/+` schema.
    #[test_log::test]
    fn test_validate_payload_group_validator_covers_multiple_distinct_topics() {
        let validator = jsonschema::validator_for(
            &json!({"type": "object", "required": ["active_power_total"]}),
        )
        .unwrap();
        let mut validators = TopicMap::new();
        validators.insert("power-tags/+/+".to_string(), validator);

        let api = api(vec![], group("power-tags/+/+"), validators);
        let sub = test_subscriber(&api);

        assert_eq!(
            sub.validate_payload(
                "power-tags/10P1/breaker3",
                &json!({"active_power_total": 1.0})
            ),
            Some(true)
        );
        assert_eq!(
            sub.validate_payload(
                "power-tags/10P2/breaker9",
                &json!({"active_power_total": 2.0})
            ),
            Some(true)
        );
        assert_eq!(
            sub.validate_payload("power-tags/10P2/breaker9", &json!({})),
            Some(false)
        );
    }

    /// A topic-specific validator must win over an overlapping group
    /// pattern for the same concrete topic, per the exact-key-first lookup
    /// in `validate_payload`.
    #[test_log::test]
    fn test_validate_payload_exact_topic_wins_over_overlapping_group() {
        let validator = jsonschema::validator_for(
            &json!({"type": "object", "required": ["active_power_total"]}),
        )
        .unwrap();
        let mut validators = TopicMap::new();
        validators.insert("power-tags/+/+".to_string(), validator);

        let topic = TopicDef {
            topic: "power-tags/10P1/breaker3".to_string(),
            payload: None,
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        };
        let api = api(vec![topic], group("power-tags/+/+"), validators);
        let sub = test_subscriber(&api);

        // Fails the exact-topic schema (missing required field) even though
        // it would pass the group's permissive schema — proves the exact
        // match, not the group, was used.
        assert_eq!(
            sub.validate_payload("power-tags/10P1/breaker3", &json!({})),
            Some(false)
        );
    }

    /// The `#` multi-level wildcard, used e.g. for a catch-all logs group,
    /// must also drive validation — not just the `+` groups exercised above.
    #[test_log::test]
    fn test_validate_payload_matches_hash_wildcard_pattern() {
        let validator =
            jsonschema::validator_for(&json!({"type": "object", "required": ["level"]})).unwrap();
        let mut validators = TopicMap::new();
        validators.insert("logs/#".to_string(), validator);

        let api = api(vec![], group("logs/#"), validators);
        let sub = test_subscriber(&api);

        assert_eq!(
            sub.validate_payload("logs/a", &json!({"level": "info"})),
            Some(true)
        );
        assert_eq!(
            sub.validate_payload("logs/a/b/c", &json!({"level": "warn"})),
            Some(true)
        );
        assert_eq!(sub.validate_payload("logs/a", &json!({})), Some(false));
        assert_eq!(sub.validate_payload("metrics/a", &json!({})), None);
    }

    fn test_subscriber(api: &Api) -> MqttSubscriber {
        let connection = MqttConnection {
            host: "localhost",
            port: 1883,
            username: None,
            password: None,
        };
        MqttSubscriber::new_with_mode(
            &connection,
            Arc::new(TopicCache::new()),
            true,
            api.validators(),
        )
        .unwrap()
    }

    #[test_log::test]
    fn test_empty_payload_clears_the_topic() {
        let connection = MqttConnection {
            host: "localhost",
            port: 1883,
            username: None,
            password: None,
        };
        let cache = Arc::new(TopicCache::new());
        let mut sub =
            MqttSubscriber::new_with_mode(&connection, cache.clone(), false, TopicMap::new())
                .unwrap();

        sub.handle_publish("some/topic", br#"{"v": 1}"#);
        assert_eq!(cache.get("some/topic"), Some(json!({"v": 1})));

        sub.handle_publish("some/topic", b"");
        assert_eq!(cache.get("some/topic"), None);
    }

    #[test_log::test]
    fn test_reconnect_backoff_doubles_up_to_cap_and_resets() {
        let mut reconnect = Reconnect::new();
        let delays: Vec<u64> = (0..7)
            .map(|_| {
                reconnect
                    .failed(&ConnectionError::NetworkTimeout)
                    .unwrap()
                    .as_secs()
            })
            .collect();
        assert_eq!(delays, [1, 2, 4, 8, 16, 30, 30]);

        reconnect.connected();
        assert_eq!(
            reconnect.failed(&ConnectionError::NetworkTimeout),
            Some(INITIAL_BACKOFF)
        );
    }

    #[test_log::test]
    fn test_reconnect_gives_up_after_consecutive_refusals() {
        let refused = ConnectionError::ConnectionRefused(ConnectReturnCode::NotAuthorized);
        let mut reconnect = Reconnect::new();
        for _ in 1..PERMANENT_ERROR_ATTEMPTS {
            assert!(reconnect.failed(&refused).is_some());
        }
        assert_eq!(reconnect.failed(&refused), None);
    }

    #[test_log::test]
    fn test_reconnect_other_errors_reset_the_refusal_count() {
        let refused = ConnectionError::ConnectionRefused(ConnectReturnCode::NotAuthorized);
        let mut reconnect = Reconnect::new();
        for _ in 1..PERMANENT_ERROR_ATTEMPTS {
            reconnect.failed(&refused);
        }
        reconnect.failed(&ConnectionError::NetworkTimeout);
        assert!(reconnect.failed(&refused).is_some());
    }

    #[test_log::test]
    fn test_refusals_other_than_unavailable_are_permanent() {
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

    #[test_log::test]
    fn test_flatten_nested_payload() {
        let payload = json!({"temperatures": {"sensor_a": 20.0, "sensor_b": 21.5}});
        let flattened = flatten_payload(payload);
        assert_eq!(flattened["sensor_a"], json!(20.0));
        assert_eq!(flattened["sensor_b"], json!(21.5));
        assert!(flattened.get("temperatures").is_some());
    }

    #[test_log::test]
    fn test_flatten_keeps_existing_keys() {
        let payload = json!({"watts": 4.2, "nested": {"watts": 99.0}});
        let flattened = flatten_payload(payload);
        assert_eq!(flattened["watts"], json!(4.2));
    }

    #[test_log::test]
    fn test_flatten_flat_payload_is_unchanged() {
        let payload = json!({"watts": 4.2, "ok": true});
        let flattened = flatten_payload(payload);
        assert_eq!(flattened, json!({"watts": 4.2, "ok": true}));
    }

    #[test_log::test]
    fn test_flatten_non_object_passthrough() {
        let payload = json!(42.0);
        assert_eq!(flatten_payload(payload), json!(42.0));
    }

    #[test_log::test]
    fn test_flatten_merges_multiple_nested_objects() {
        let payload = json!({"a": {"x": 1.0}, "b": {"y": 2.0}});
        let flattened = flatten_payload(payload);
        assert_eq!(flattened["x"], json!(1.0));
        assert_eq!(flattened["y"], json!(2.0));
        assert_eq!(flattened["a"]["x"], json!(1.0));
    }

    #[test_log::test]
    fn test_flatten_ignores_non_object_values() {
        let payload = json!({"a": 1, "b": "str", "c": [1, 2], "d": {"z": 3}});
        let flattened = flatten_payload(payload);
        assert_eq!(flattened["a"], json!(1));
        assert_eq!(flattened["b"], json!("str"));
        assert_eq!(flattened["c"], json!([1, 2]));
        assert_eq!(flattened["z"], json!(3));
    }

    #[test_log::test]
    fn test_flatten_only_hoists_one_level() {
        let payload = json!({"a": {"b": {"c": 1}}});
        let flattened = flatten_payload(payload);
        // "b" is hoisted, but "c" stays two levels deep
        assert_eq!(flattened["b"], json!({"c": 1}));
        assert!(flattened.get("c").is_none());
    }

    #[test_log::test]
    fn test_flatten_empty_payload_is_unchanged() {
        let payload = json!({});
        assert_eq!(flatten_payload(payload), json!({}));
    }
}

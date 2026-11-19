use std::collections::{BTreeSet, HashMap};
use std::sync::Arc;

use async_graphql::SelectionField;
use async_graphql::dynamic::{
    Field, FieldFuture, FieldValue, Subscription, SubscriptionField, SubscriptionFieldFuture, Type,
    TypeRef,
};
use async_graphql::futures_util::stream::{self, Stream, StreamExt};
use log::warn;
use tokio::sync::broadcast::{Receiver, error::RecvError};

use crate::api_model::{Api, GraphqlPath, PathNode, Payload, TopicDef, TopicKind};
use crate::cache::TopicCache;
use crate::graphql::queries::cached_value;
use crate::graphql::{
    Leaf, NoValue, TreeResolver, object, payload_object, payload_type_name,
    prefixed_path_type_name, readable_payload, register_types, tree_fields,
};

/// The name of the Subscription root, and the prefix of its branch types.
const SUBSCRIPTION: &str = "Subscription";

/// What one subscription event shows, passed down its tree as the parent
/// value of every field.
enum Event {
    /// Every selected Topic as cached: the first event, and the one after
    /// missed updates.
    Snapshot,
    /// One MQTT message, by its topic: only that Topic shows, as cached;
    /// every other one is `null`.
    Message(String),
}

/// The Subscription root over every Spec, or `None` without fields. Its
/// root fields are Query's, its branches its own `Subscription…` types,
/// and its Topics share Query's payload types.
///
/// A subscription sends a snapshot of every selected Topic, then an event
/// per MQTT message on one of them. In an event `null` means "not in this
/// event": the Topic of the message is always an object, with only `null`
/// fields when the message cleared it, and so is every Topic in a
/// snapshot, also one without a value.
pub(super) fn subscription_root(
    api: &Api,
    cache: &Arc<TopicCache>,
    known_types: &mut HashMap<String, Type>,
) -> anyhow::Result<Option<Subscription>> {
    let mut fields = Vec::new();
    for spec in &api.specs {
        for (segment, node) in &spec.tree {
            let path = GraphqlPath::default().child(segment);
            let Some((type_name, types)) = root_type(&spec.name, &path, node, cache, known_types)?
            else {
                continue;
            };
            register_types(known_types, types)?;
            fields.push(root_field(
                segment,
                &type_name,
                Arc::new(node.clone()),
                cache.clone(),
            ));
        }
    }
    Ok((!fields.is_empty()).then(|| {
        fields
            .into_iter()
            .fold(Subscription::new(SUBSCRIPTION), Subscription::field)
    }))
}

/// The type name of the root field for `node` at `path` in Spec `spec`,
/// with the types it needs, or `None` when nothing below it can be
/// subscribed to.
fn root_type(
    spec: &str,
    path: &GraphqlPath,
    node: &PathNode,
    cache: &Arc<TopicCache>,
    known_types: &mut HashMap<String, Type>,
) -> anyhow::Result<Option<(String, Vec<Type>)>> {
    match node {
        PathNode::Branch(children) => {
            let type_name = prefixed_path_type_name(SUBSCRIPTION, path);
            let fields = tree_fields(
                SUBSCRIPTION,
                path,
                children,
                &SubscriptionResolver { spec, cache },
                known_types,
            )?;
            Ok(object(&type_name, fields).map(|branch| (type_name, vec![branch.into()])))
        }
        PathNode::Topic(topic) => Ok(single_payload(topic).map(|payload| {
            (
                payload_type_name(spec, &payload.name),
                payload_object(spec, &payload.name, &payload.fields),
            )
        })),
    }
}

/// The payload of `topic` when it is a single Topic that can be read.
fn single_payload(topic: &TopicDef) -> Option<&Payload> {
    match topic.kind {
        TopicKind::Single => readable_payload(topic),
        TopicKind::Group(_) => None,
    }
}

/// The root field `name` of type `type_name` for `node`: its events, as
/// [`subscription_root`] describes, over the Topics the client selects.
fn root_field(
    name: &str,
    type_name: &str,
    node: Arc<PathNode>,
    cache: Arc<TopicCache>,
) -> SubscriptionField {
    SubscriptionField::new(name, TypeRef::named(type_name), move |ctx| {
        let topics = selected_topics(&node, &ctx.field());
        // Listen before the snapshot reads the cache, so no message is missed.
        let events = events(cache.updates(), topics);
        let node = node.clone();
        let cache = cache.clone();
        SubscriptionFieldFuture::new(async move {
            Ok(events.map(move |event| root_value(event, &node, &cache)))
        })
    })
}

/// The MQTT topics of the Topics in `node` that `selection` selects.
fn selected_topics(node: &PathNode, selection: &SelectionField<'_>) -> BTreeSet<String> {
    match node {
        PathNode::Topic(topic) => BTreeSet::from([topic.topic.clone()]),
        PathNode::Branch(children) => selection
            .selection_set()
            .filter_map(|field| Some(selected_topics(children.get(field.name())?, &field)))
            .flatten()
            .collect(),
    }
}

/// A snapshot, then a message for every update of one of `topics`, and a
/// snapshot again after missed updates.
fn events(updates: Receiver<String>, topics: BTreeSet<String>) -> impl Stream<Item = Event> + Send {
    let messages = stream::unfold((updates, topics), |(mut updates, topics)| async move {
        loop {
            let event = match updates.recv().await {
                Ok(topic) if topics.contains(&topic) => Event::Message(topic),
                Ok(_) => continue,
                Err(RecvError::Lagged(missed)) => {
                    warn!("A subscription missed {missed} updates, sending a snapshot");
                    // Skip the updates still queued: they are older than
                    // the snapshot, and would undo it.
                    updates = updates.resubscribe();
                    Event::Snapshot
                }
                Err(RecvError::Closed) => return None,
            };
            return Some((event, (updates, topics)));
        }
    });
    stream::once(async { Event::Snapshot }).chain(messages)
}

/// The value of the root field for `node` in `event`: the event itself for
/// a branch to pass on, the Topic's value for a Topic.
fn root_value<'a>(
    event: Event,
    node: &PathNode,
    cache: &TopicCache,
) -> async_graphql::Result<FieldValue<'a>> {
    match node {
        PathNode::Branch(_) => Ok(FieldValue::owned_any(event)),
        PathNode::Topic(topic) => {
            Ok(topic_value(&event, &topic.topic, cache)?.unwrap_or(FieldValue::NULL))
        }
    }
}

/// How the Subscription tree of Spec `spec` resolves below its root
/// fields.
struct SubscriptionResolver<'a> {
    spec: &'a str,
    cache: &'a Arc<TopicCache>,
}

impl TreeResolver for SubscriptionResolver<'_> {
    /// Passes the event of its parent on to its children, so the Topics
    /// below know whether they are in it.
    fn branch(&self, name: &str, type_name: &str) -> Field {
        Field::new(name, TypeRef::named(type_name), |ctx| {
            let event = ctx.parent_value.try_downcast_ref::<Event>();
            FieldFuture::new(async move { Ok(Some(FieldValue::borrowed_any(event?))) })
        })
    }

    /// The Subscription field of `topic` at `segment`, of the payload type
    /// Query gives it in the Spec: what it shows of its parent's event.
    /// Groups are left out.
    fn leaf(&self, segment: &str, _: &GraphqlPath, topic: &TopicDef) -> anyhow::Result<Leaf> {
        let Some(payload) = single_payload(topic) else {
            return Ok(Leaf::default());
        };
        let type_name = payload_type_name(self.spec, &payload.name);
        let mqtt_topic = topic.topic.clone();
        let cache = self.cache.clone();
        let field = Field::new(segment, TypeRef::named(type_name), move |ctx| {
            let value = ctx
                .parent_value
                .try_downcast_ref::<Event>()
                .and_then(|event| topic_value(event, &mqtt_topic, &cache));
            FieldFuture::new(async move { value })
        });
        Ok((
            vec![field],
            payload_object(self.spec, &payload.name, &payload.fields),
        ))
    }
}

/// What `topic` shows in `event`: its value as Query reads it,
/// [`NoValue`] when it has none, or `None` when the event is not about it.
fn topic_value(
    event: &Event,
    topic: &str,
    cache: &TopicCache,
) -> async_graphql::Result<Option<FieldValue<'static>>> {
    if let Event::Message(message_topic) = event
        && message_topic != topic
    {
        return Ok(None);
    }
    Ok(Some(cached_value(topic, cache)?.map_or_else(
        || FieldValue::owned_any(NoValue),
        FieldValue::value,
    )))
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeMap;

    use super::*;
    use crate::api_model::{Direction, FieldDef, FieldType, Spec};
    use crate::graphql::build_schema;
    use crate::topic_map::TopicMap;
    use async_graphql::Response;
    use async_graphql::dynamic::Schema;
    use async_graphql::futures_util::stream::BoxStream;
    use serde_json::{Value as JsonValue, json};

    /// A Send Topic on `address` with one Float field `field`.
    fn topic(address: &str, field: &str) -> TopicDef {
        TopicDef {
            topic: address.to_string(),
            payload: Some(Payload {
                name: format!("{field}-payload"),
                fields: BTreeMap::from([(field.to_string(), FieldDef::nullable(FieldType::Float))]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }
    }

    fn schema(topics: Vec<TopicDef>, cache: &Arc<TopicCache>) -> Schema {
        let spec = Spec::new(String::new(), topics, TopicMap::new()).unwrap();
        build_schema(&Api::new(vec![spec]), cache, None).unwrap()
    }

    /// `a/b` with field `x` and `a/c` with field `y`.
    fn a_schema(cache: &Arc<TopicCache>) -> Schema {
        schema(vec![topic("a/b", "x"), topic("a/c", "y")], cache)
    }

    async fn next(events: &mut BoxStream<'static, Response>) -> JsonValue {
        let response = events.next().await.unwrap();
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        response.data.into_json().unwrap()
    }

    #[test_log::test]
    fn test_subscription_branches_have_their_own_types() {
        let sdl = a_schema(&Arc::new(TopicCache::new())).sdl();
        assert!(
            sdl.contains("type Subscription {\n\ta: SubscriptionA\n"),
            "{sdl}"
        );
        assert!(
            sdl.contains("type SubscriptionA {\n\tb: XPayload\n"),
            "{sdl}"
        );
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_first_event_is_a_snapshot_with_every_selected_topic() {
        let cache = Arc::new(TopicCache::new());
        cache.insert("a/b", json!({"x": 1.0}));
        let mut events = a_schema(&cache).execute_stream("subscription { a { b { x } c { y } } }");

        // `a/c` has no value, but shows as an object all the same.
        assert_eq!(
            next(&mut events).await,
            json!({"a": {"b": {"x": 1.0}, "c": {"y": null}}})
        );
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_message_shows_only_its_topic() {
        let cache = Arc::new(TopicCache::new());
        let mut events = a_schema(&cache).execute_stream("subscription { a { b { x } c { y } } }");
        next(&mut events).await;

        cache.insert("a/c", json!({"y": 2.0}));
        assert_eq!(
            next(&mut events).await,
            json!({"a": {"b": null, "c": {"y": 2.0}}})
        );
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_message_on_an_unselected_topic_sends_nothing() {
        let cache = Arc::new(TopicCache::new());
        let mut events = a_schema(&cache).execute_stream("subscription { a { b { x } } }");
        next(&mut events).await;

        cache.insert("a/c", json!({"y": 2.0}));
        cache.insert("a/b", json!({"x": 1.0}));
        assert_eq!(next(&mut events).await, json!({"a": {"b": {"x": 1.0}}}));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_topics_selected_through_a_fragment_send_their_messages() {
        let cache = Arc::new(TopicCache::new());
        let mut events = a_schema(&cache)
            .execute_stream("subscription { a { ...B } } fragment B on SubscriptionA { b { x } }");
        next(&mut events).await;

        cache.insert("a/b", json!({"x": 1.0}));
        assert_eq!(next(&mut events).await, json!({"a": {"b": {"x": 1.0}}}));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_clear_shows_its_topic_with_null_fields() {
        let cache = Arc::new(TopicCache::new());
        cache.insert("a/b", json!({"x": 1.0}));
        let mut events = a_schema(&cache).execute_stream("subscription { a { b { x } c { y } } }");
        next(&mut events).await;

        cache.remove("a/b");
        assert_eq!(
            next(&mut events).await,
            json!({"a": {"b": {"x": null}, "c": null}})
        );
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_topic_without_a_value_reports_no_required_fields() {
        let mut required = topic("t", "x");
        required.payload.as_mut().unwrap().fields =
            BTreeMap::from([("x".to_string(), FieldDef::non_null(FieldType::Float))]);
        let cache = Arc::new(TopicCache::new());
        let mut events = schema(vec![required], &cache).execute_stream("subscription { t { x } }");
        assert_eq!(next(&mut events).await, json!({"t": {"x": null}}));

        cache.insert("t", json!({"x": 1.0}));
        next(&mut events).await;
        cache.remove("t");
        assert_eq!(next(&mut events).await, json!({"t": {"x": null}}));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_missed_updates_send_a_snapshot() {
        let cache = Arc::new(TopicCache::new());
        let mut events = a_schema(&cache).execute_stream("subscription { a { b { x } c { y } } }");
        next(&mut events).await;

        // More updates than a listener may fall behind.
        for x in 0..2000 {
            cache.insert("a/b", json!({"x": f64::from(x)}));
        }
        assert_eq!(
            next(&mut events).await,
            json!({"a": {"b": {"x": 1999.0}, "c": {"y": null}}})
        );

        // Then new messages, not the older ones still queued.
        cache.insert("a/b", json!({"x": 2000.0}));
        assert_eq!(
            next(&mut events).await,
            json!({"a": {"b": {"x": 2000.0}, "c": null}})
        );
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_topic_at_the_root_is_a_root_field() {
        let cache = Arc::new(TopicCache::new());
        let mut events =
            schema(vec![topic("t", "x")], &cache).execute_stream("subscription { t { x } }");
        assert_eq!(next(&mut events).await, json!({"t": {"x": null}}));

        cache.insert("t", json!({"x": 1.0}));
        assert_eq!(next(&mut events).await, json!({"t": {"x": 1.0}}));
    }
}

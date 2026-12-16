use std::collections::{BTreeSet, HashMap};
use std::sync::Arc;

use async_graphql::SelectionField;
use async_graphql::Value as GraphQlValue;
use async_graphql::dynamic::{
    Field, FieldFuture, FieldValue, Subscription, SubscriptionField, SubscriptionFieldFuture, Type,
    TypeRef,
};
use async_graphql::futures_util::stream::{self, Stream, StreamExt};
use serde_json::Value as JsonValue;
use tokio::sync::broadcast::{Receiver, error::RecvError};
use tracing::warn;

use crate::api_model::{Api, GraphqlPath, MetadataByTopic, PathNode, TopicDef, TopicKind};
use crate::cache::TopicCache;
use crate::graphql::groups::{cached_rows, group_row, member_types, value_metadata_json};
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
    /// One MQTT message, by its topic: only that Topic or Member shows, as
    /// cached; every other one is `null`.
    Message(String),
}

/// What a Subscription leaf shows of an event.
enum Shown {
    /// A single Topic, by its MQTT topic.
    Topic(String),
    /// A Group's Members, with the descriptors of their values.
    Group {
        members: MetadataByTopic,
        value_meta: JsonValue,
    },
}

/// What a root field resolves an event to.
enum Root {
    /// The event itself, for its branch fields to pass on.
    Branch,
    /// What its leaf shows of the event.
    Leaf(Shown),
}

/// The Subscription root over every Spec, or `None` without fields. Its
/// root fields are Query's, its branches its own `Subscription…` types,
/// and its Topics and Groups share Query's types.
///
/// A subscription sends a snapshot of every selected Topic, then an event
/// per MQTT message on one of them, both read from the cache as Query
/// reads it. In an event `null` means "not in this
/// event": the Topic of the message is always an object, with only `null`
/// fields when the message cleared it, and so is every Topic in a
/// snapshot, also one without a value. A Group lists every Member in a
/// snapshot, and in a message only the Member it came in on. A Group's
/// Buckets are left out: a client groups the Members itself.
pub(super) fn subscription_root(
    api: &Api,
    cache: &Arc<TopicCache>,
    known_types: &mut HashMap<String, Type>,
) -> anyhow::Result<Option<Subscription>> {
    let mut fields = Vec::new();
    for spec in &api.specs {
        for (segment, node) in &spec.tree {
            let path = GraphqlPath::default().child(segment);
            let Some((type_ref, types, root)) =
                root_parts(&spec.name, segment, &path, node, cache, known_types)?
            else {
                continue;
            };
            register_types(known_types, types)?;
            fields.push(root_field(
                segment,
                type_ref,
                Arc::new(node.clone()),
                Arc::new(root),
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

/// The type of the root field `segment` for `node` at `path` in Spec
/// `spec`, the types it needs and what it resolves an event to, or `None`
/// when nothing below it can be subscribed to.
fn root_parts(
    spec: &str,
    segment: &str,
    path: &GraphqlPath,
    node: &PathNode,
    cache: &Arc<TopicCache>,
    known_types: &mut HashMap<String, Type>,
) -> anyhow::Result<Option<(TypeRef, Vec<Type>, Root)>> {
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
            Ok(object(&type_name, fields)
                .map(|branch| (TypeRef::named(type_name), vec![branch.into()], Root::Branch)))
        }
        PathNode::Topic(topic) => Ok(leaf_parts(spec, segment, path, topic)?
            .map(|(type_ref, types, shown)| (type_ref, types, Root::Leaf(shown)))),
    }
}

/// The type of the leaf for `topic` at `segment` and `path`, the types it
/// needs and what it shows: Query's types, named after Spec `spec`.
/// `None` when it cannot be read.
fn leaf_parts(
    spec: &str,
    segment: &str,
    path: &GraphqlPath,
    topic: &TopicDef,
) -> anyhow::Result<Option<(TypeRef, Vec<Type>, Shown)>> {
    let Some(payload) = readable_payload(topic) else {
        return Ok(None);
    };
    Ok(match &topic.kind {
        TopicKind::Single => Some((
            TypeRef::named(payload_type_name(spec, &payload.name)),
            payload_object(spec, &payload.name, &payload.fields),
            Shown::Topic(topic.topic.clone()),
        )),
        TopicKind::Group(group) => {
            member_types(segment, path, &topic.topic, payload, group)?.map(|(item_type, types)| {
                (
                    TypeRef::named_list(item_type),
                    types,
                    Shown::Group {
                        members: group.topic_metadata.clone(),
                        value_meta: value_metadata_json(payload, group),
                    },
                )
            })
        }
    })
}

/// The root field `name` of type `type_ref` for `node`: its events, as
/// [`subscription_root`] describes, over the Topics the client selects.
fn root_field(
    name: &str,
    type_ref: TypeRef,
    node: Arc<PathNode>,
    root: Arc<Root>,
    cache: Arc<TopicCache>,
) -> SubscriptionField {
    SubscriptionField::new(name, type_ref, move |ctx| {
        let topics = selected_topics(&node, &ctx.field());
        // Listen before the snapshot reads the cache, so no message is missed.
        let events = events(cache.updates(), topics);
        let root = root.clone();
        let cache = cache.clone();
        SubscriptionFieldFuture::new(async move {
            Ok(events.map(move |event| match &*root {
                Root::Branch => Ok(FieldValue::owned_any(event)),
                Root::Leaf(shown) => Ok(shown.value(&event, &cache)?.unwrap_or(FieldValue::NULL)),
            }))
        })
    })
}

/// The MQTT topics of the Topics and Group Members in `node` that
/// `selection` selects.
fn selected_topics(node: &PathNode, selection: &SelectionField<'_>) -> BTreeSet<String> {
    match node {
        PathNode::Topic(topic) => match &topic.kind {
            TopicKind::Single => BTreeSet::from([topic.topic.clone()]),
            TopicKind::Group(group) => group.topic_metadata.keys().cloned().collect(),
        },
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

    /// The Subscription field of `topic` at `segment` and `path`, of the
    /// type Query gives it in the Spec: what it shows of its parent's event.
    fn leaf(&self, segment: &str, path: &GraphqlPath, topic: &TopicDef) -> anyhow::Result<Leaf> {
        let Some((type_ref, types, shown)) = leaf_parts(self.spec, segment, path, topic)? else {
            return Ok(Leaf::default());
        };
        let cache = self.cache.clone();
        let field = Field::new(segment, type_ref, move |ctx| {
            let value = ctx
                .parent_value
                .try_downcast_ref::<Event>()
                .and_then(|event| shown.value(event, &cache));
            FieldFuture::new(async move { value })
        });
        Ok((vec![field], types))
    }
}

impl Shown {
    /// What this leaf shows in `event`, or `None` when the event is not
    /// about it.
    fn value(
        &self,
        event: &Event,
        cache: &TopicCache,
    ) -> async_graphql::Result<Option<FieldValue<'static>>> {
        match self {
            Self::Topic(topic) => topic_value(event, topic, cache),
            Self::Group {
                members,
                value_meta,
            } => Ok(member_rows(event, members, value_meta, cache)
                .map(GraphQlValue::from_json)
                .transpose()?
                .map(FieldValue::value)),
        }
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

/// The Members of a Group that `event` shows, as Query's rows: every one
/// in a snapshot, the one a message came in on, or `None` when the message
/// is on another topic.
fn member_rows(
    event: &Event,
    members: &MetadataByTopic,
    value_meta: &JsonValue,
    cache: &TopicCache,
) -> Option<JsonValue> {
    match event {
        Event::Snapshot => Some(cached_rows(members, value_meta, cache)),
        Event::Message(topic) => {
            let metadata = members.get(topic)?;
            let row = group_row(topic, metadata, cache, Some(value_meta));
            Some(JsonValue::Array(vec![row]))
        }
    }
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeMap;

    use super::*;
    use crate::api_model::{Direction, FieldDef, FieldType, GroupDef, Payload, Spec};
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

    /// A Group on `address` with field `x` and a Member for each of
    /// `members`, whose `name` metadata is its last topic level.
    fn group(address: &str, members: &[&str]) -> TopicDef {
        let topic_metadata = members
            .iter()
            .map(|member| {
                let name = member.rsplit('/').next().unwrap();
                (
                    member.to_string(),
                    BTreeMap::from([("name".to_string(), json!(name))]),
                )
            })
            .collect();
        TopicDef {
            kind: TopicKind::Group(GroupDef {
                field_attributes: BTreeMap::new(),
                topic_metadata,
                group_by: "name".to_string(),
            }),
            ..topic(address, "x")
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

    /// `a/b` with field `x` and the Group `a/m/+` with Members `a/m/1` and
    /// `a/m/2`.
    fn group_schema(cache: &Arc<TopicCache>) -> Schema {
        schema(
            vec![topic("a/b", "x"), group("a/m/+", &["a/m/1", "a/m/2"])],
            cache,
        )
    }

    const GROUP_SUBSCRIPTION: &str =
        "subscription { a { b { x } m { topic metadata { name } values { x } } } }";

    #[test_log::test]
    fn test_group_has_query_types() {
        let sdl = group_schema(&Arc::new(TopicCache::new())).sdl();
        assert!(
            sdl.contains("type SubscriptionA {\n\tb: XPayload\n\tm: [QueryAMTopic]\n"),
            "{sdl}"
        );
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_snapshot_lists_every_member_as_query_does() {
        let cache = Arc::new(TopicCache::new());
        cache.insert("a/m/1", json!({"x": 1.0}));
        let schema = group_schema(&cache);
        let query = schema
            .execute("{ a { m { topic metadata { name } values { x } } } }")
            .await;
        let mut events = schema.execute_stream(GROUP_SUBSCRIPTION);

        let query = query.data.into_json().unwrap();
        assert_eq!(next(&mut events).await["a"]["m"], query["a"]["m"]);
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_message_on_a_member_shows_only_that_member() {
        let cache = Arc::new(TopicCache::new());
        cache.insert("a/m/1", json!({"x": 1.0}));
        let mut events = group_schema(&cache).execute_stream(GROUP_SUBSCRIPTION);
        next(&mut events).await;

        cache.insert("a/m/2", json!({"x": 2.0}));
        assert_eq!(
            next(&mut events).await,
            json!({"a": {"b": null, "m": [
                {"topic": "a/m/2", "metadata": {"name": "2"}, "values": {"x": 2.0}}
            ]}})
        );

        cache.insert("a/b", json!({"x": 3.0}));
        assert_eq!(
            next(&mut events).await,
            json!({"a": {"b": {"x": 3.0}, "m": null}})
        );
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_clear_shows_its_member_without_values() {
        let cache = Arc::new(TopicCache::new());
        cache.insert("a/m/1", json!({"x": 1.0}));
        let mut events = group_schema(&cache).execute_stream(GROUP_SUBSCRIPTION);
        next(&mut events).await;

        cache.remove("a/m/1");
        assert_eq!(
            next(&mut events).await,
            json!({"a": {"b": null, "m": [
                {"topic": "a/m/1", "metadata": {"name": "1"}, "values": null}
            ]}})
        );
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_group_at_the_root_is_a_root_field() {
        let cache = Arc::new(TopicCache::new());
        let mut events = schema(vec![group("g/+", &["g/1", "g/2"])], &cache)
            .execute_stream("subscription { g { topic values { x } } }");
        assert_eq!(
            next(&mut events).await,
            json!({"g": [{"topic": "g/1", "values": null}, {"topic": "g/2", "values": null}]})
        );

        cache.insert("g/2", json!({"x": 2.0}));
        assert_eq!(
            next(&mut events).await,
            json!({"g": [{"topic": "g/2", "values": {"x": 2.0}}]})
        );
    }
}

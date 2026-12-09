use std::sync::Arc;

use async_graphql::Value as GraphQlValue;
use async_graphql::dynamic::{Field, TypeRef};
use log::{info, warn};

use crate::api_model::{Direction, GraphqlPath, TopicDef, TopicKind};
use crate::cache::TopicCache;
use crate::graphql::groups::register_group_queries;
use crate::graphql::{Leaf, TreeResolver, non_null, payload_object, payload_type_name};

/// How the Query tree of Spec `spec` resolves.
pub(super) struct QueryResolver<'a> {
    pub(super) spec: &'a str,
    pub(super) cache: &'a Arc<TopicCache>,
}

impl TreeResolver for QueryResolver<'_> {
    /// The Query fields of `topic` at `path`. A Topic only a client can set
    /// belongs to Mutation alone. Payload types are named after the Spec.
    fn leaf(&self, segment: &str, path: &GraphqlPath, topic: &TopicDef) -> anyhow::Result<Leaf> {
        let &Self { spec, cache } = self;
        if topic.operation != Direction::Send {
            return Ok(Leaf::default());
        }
        info!("Building schema for topic {}", topic.topic);
        let Some(payload) = topic.payload.as_ref() else {
            warn!("Topic {} without payload, ignoring", topic.topic);
            return Ok(Leaf::default());
        };
        if payload.name.is_empty() {
            warn!(
                "Topic {} would create an invalid payload type, ignoring",
                topic.topic
            );
            return Ok(Leaf::default());
        }

        match &topic.kind {
            TopicKind::Single => {
                let type_name = payload_type_name(spec, &payload.name);
                let field = payload_query_field(segment, &topic.topic, &type_name, cache);
                Ok((
                    vec![field],
                    payload_object(spec, &payload.name, &payload.fields),
                ))
            }
            TopicKind::Group(group) => {
                let leaf =
                    register_group_queries(segment, path, &topic.topic, payload, group, cache)?;
                Ok(leaf.unwrap_or_default())
            }
        }
    }
}

/// The `<Topic>` query field, of the payload object type `type_name`:
/// resolves to the topic's whole cached MQTT payload object. The object's
/// scalar subfields project from this value (see [`payload_field`]), so the
/// payload is read from the cache exactly once per query.
pub(super) fn payload_query_field(
    name: &str,
    topic: &str,
    type_name: &str,
    cache: &Arc<TopicCache>,
) -> Field {
    let obj_ref = TypeRef::named(type_name);
    let topic = topic.to_string();
    let cache_for_query = cache.clone();
    Field::new(name, obj_ref, move |_ctx| {
        let val = cache_for_query.get(&topic);
        async_graphql::dynamic::FieldFuture::new(async move {
            let value = val.map(GraphQlValue::from_json).transpose()?;
            Ok(non_null(value))
        })
    })
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeMap;

    use super::*;
    use crate::api_model::{
        Api, Direction, FieldDef, FieldType, Payload, Spec, TopicDef, TopicKind,
    };
    use crate::graphql::build_schema;
    use crate::http::router;
    use crate::topic_map::TopicMap;
    use axum::http::StatusCode;
    use serde_json::json;
    use tower::ServiceExt;

    fn api(topics: Vec<TopicDef>) -> Api {
        Api::new(vec![
            Spec::new(String::new(), topics, TopicMap::new()).unwrap(),
        ])
    }

    #[test_log::test]
    fn test_build_schema_for_one_topic() {
        let topics = vec![TopicDef {
            topic: "test/channel".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([
                    ("value".to_string(), FieldDef::nullable(FieldType::Float)),
                    ("ok".to_string(), FieldDef::nullable(FieldType::Boolean)),
                ]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        let cache = Arc::new(TopicCache::new());
        let _schema = build_schema(&api(topics), &cache, None).unwrap();
        // Schema builds without panicking
    }

    #[test_log::test]
    fn test_digit_prefixed_topic_is_valid() {
        let topics = vec![TopicDef {
            topic: "123/topic".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([("x".to_string(), FieldDef::nullable(FieldType::Float))]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        let schema = build_schema(&api(topics), &Arc::new(TopicCache::new()), None).unwrap();
        let sdl = schema.sdl();
        assert!(sdl.contains("Query123"), "{sdl}");
    }

    #[test_log::test]
    fn test_empty_topic_is_listed_but_not_queryable() {
        // A topic without scalar fields must not crash schema building;
        // it stays visible via `topics` but has no query type.
        let topics = vec![TopicDef {
            topic: "empty/topic".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::new(),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        let err = build_schema(&api(topics), &Arc::new(TopicCache::new()), None).unwrap_err();
        assert!(err.to_string().contains("Query has no queryable children"));
    }

    #[test_log::test]
    fn test_field_types_in_schema() {
        let topics = vec![TopicDef {
            topic: "t".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([
                    ("f_float".to_string(), FieldDef::nullable(FieldType::Float)),
                    ("f_int".to_string(), FieldDef::nullable(FieldType::Int)),
                    ("f_bool".to_string(), FieldDef::nullable(FieldType::Boolean)),
                    ("f_str".to_string(), FieldDef::nullable(FieldType::String)),
                ]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        let schema = build_schema(&api(topics), &Arc::new(TopicCache::new()), None).unwrap();
        let sdl = schema.sdl();
        assert!(sdl.contains("fFloat: Float"), "{sdl}");
        assert!(sdl.contains("fInt: Int"), "{sdl}");
        assert!(sdl.contains("fBool: Boolean"), "{sdl}");
        assert!(sdl.contains("fStr: String"), "{sdl}");
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_query_returns_cached_values() {
        let topics = vec![TopicDef {
            topic: "test/channel".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([
                    ("value".to_string(), FieldDef::nullable(FieldType::Float)),
                    ("ok".to_string(), FieldDef::nullable(FieldType::Boolean)),
                    ("label".to_string(), FieldDef::nullable(FieldType::String)),
                ]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        let cache = Arc::new(TopicCache::new());
        cache.insert(
            "test/channel",
            json!({"value": 23.5, "ok": true, "label": "hello"}),
        );
        let schema = build_schema(&api(topics), &cache, None).unwrap();

        let response = schema
            .execute("{ test { channel { value ok label } } }")
            .await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();
        assert_eq!(data["test"]["channel"]["value"], json!(23.5));
        assert_eq!(data["test"]["channel"]["ok"], json!(true));
        assert_eq!(data["test"]["channel"]["label"], json!("hello"));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_query_returns_integers_above_i64_exactly() {
        // A `JSON` field, as `Int` is 32-bit and `Float` would round.
        let topics = vec![TopicDef {
            topic: "test/channel".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([(
                    "counter".to_string(),
                    FieldDef::nullable(FieldType::Json),
                )]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        let cache = Arc::new(TopicCache::new());
        cache.insert("test/channel", json!({"counter": u64::MAX}));
        let schema = build_schema(&api(topics), &cache, None).unwrap();

        let response = schema.execute("{ test { channel { counter } } }").await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();
        assert_eq!(data["test"]["channel"]["counter"], json!(u64::MAX));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_query_returns_null_for_missing_topic() {
        let topics = vec![TopicDef {
            topic: "test/channel".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([(
                    "value".to_string(),
                    FieldDef::nullable(FieldType::Float),
                )]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        let schema = build_schema(&api(topics), &Arc::new(TopicCache::new()), None).unwrap();

        let response = schema.execute("{ test { channel { value } } }").await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();
        assert_eq!(data["test"]["channel"], json!(null));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_query_returns_null_for_null_payload() {
        let topics = vec![TopicDef {
            topic: "test/channel".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([(
                    "value".to_string(),
                    FieldDef::nullable(FieldType::Float),
                )]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        let cache = Arc::new(TopicCache::new());
        cache.insert("test/channel", json!(null));
        let schema = build_schema(&api(topics), &cache, None).unwrap();

        let response = schema.execute("{ test { channel { value } } }").await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();
        assert_eq!(data["test"]["channel"], json!(null));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_query_returns_null_for_missing_field() {
        let topics = vec![TopicDef {
            topic: "test/channel".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([(
                    "value".to_string(),
                    FieldDef::nullable(FieldType::Float),
                )]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        let cache = Arc::new(TopicCache::new());
        cache.insert("test/channel", json!({"other": 1.0}));
        let schema = build_schema(&api(topics), &cache, None).unwrap();

        let response = schema.execute("{ test { channel { value } } }").await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();
        assert_eq!(data["test"]["channel"]["value"], json!(null));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_query_unknown_field_errors() {
        let topics = vec![TopicDef {
            topic: "test/channel".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([(
                    "value".to_string(),
                    FieldDef::nullable(FieldType::Float),
                )]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        let schema = build_schema(&api(topics), &Arc::new(TopicCache::new()), None).unwrap();

        let response = schema.execute("{ test { channel { nope } } }").await;
        assert_ne!(response.errors, []);
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_query_multiple_topics() {
        let topics = vec![
            TopicDef {
                topic: "a/b".to_string(),
                payload: Some(Payload {
                    name: "payload1".to_string(),
                    fields: BTreeMap::from([(
                        "x".to_string(),
                        FieldDef::nullable(FieldType::Float),
                    )]),
                }),
                operation: Direction::Send,
                ttl_secs: None,
                setter: None,
                kind: TopicKind::Single,
            },
            TopicDef {
                topic: "a/c".to_string(),
                payload: Some(Payload {
                    name: "payload2".to_string(),
                    fields: BTreeMap::from([(
                        "y".to_string(),
                        FieldDef::nullable(FieldType::Float),
                    )]),
                }),
                operation: Direction::Send,
                ttl_secs: None,
                setter: None,
                kind: TopicKind::Single,
            },
        ];

        let cache = Arc::new(TopicCache::new());
        cache.insert("a/b", json!({"x": 1.5}));
        cache.insert("a/c", json!({"y": 2.5}));
        let schema = build_schema(&api(topics), &cache, None).unwrap();

        // Topics sharing a prefix share one branch.
        let response = schema.execute("{ a { b { x } c { y } } }").await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();
        assert_eq!(data["a"]["b"]["x"], json!(1.5));
        assert_eq!(data["a"]["c"]["y"], json!(2.5));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_graphql_endpoint_returns_cached_values() {
        let topics = vec![TopicDef {
            topic: "test/channel".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([(
                    "value".to_string(),
                    FieldDef::nullable(FieldType::Float),
                )]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Single,
        }];

        let cache = Arc::new(TopicCache::new());
        cache.insert("test/channel", json!({"value": 42.0}));
        let app = router(build_schema(&api(topics), &cache, None).unwrap());

        let request = axum::http::Request::builder()
            .method("POST")
            .uri("/graphql")
            .header("content-type", "application/json")
            .body(axum::body::Body::from(
                r#"{"query": "{ test { channel { value } } }"}"#,
            ))
            .unwrap();

        let response = app.oneshot(request).await.unwrap();
        assert_eq!(response.status(), StatusCode::OK);

        let body = axum::body::to_bytes(response.into_body(), 1024 * 1024)
            .await
            .unwrap();
        let data: serde_json::Value = serde_json::from_slice(&body).unwrap();
        assert_eq!(data["data"]["test"]["channel"]["value"], json!(42.0));
    }
}

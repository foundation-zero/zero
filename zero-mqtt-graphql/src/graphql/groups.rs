use std::collections::{BTreeMap, BTreeSet};
use std::iter::once;
use std::sync::Arc;

use crate::graphql::{non_null, path_type_name, payload_object, payload_type_name};
use async_graphql::Name;
use async_graphql::Value as GraphQlValue;
use async_graphql::dynamic::{Field, FieldValue, InputValue, Object, Type, TypeRef};
use serde_json::Value as JsonValue;
use tracing::warn;

use crate::api_model::{GraphqlPath, GroupDef, MetadataByTopic, Payload};
use crate::cache::TopicCache;
use crate::naming::{is_reserved_name, sanitize_to_graphql_name};

/// A group's rows partitioned into buckets by the `group_by` metadata
/// attribute: bucket id → `(topic, metadata)` pairs.
type GroupedRows = BTreeMap<String, Vec<(String, BTreeMap<String, JsonValue>)>>;

/// Union of a group's sanitized metadata keys minus the reserved `values`
/// key — occupied by the live-field descriptors, so a static attribute of
/// that name would panic on duplicate field registration. Returns `None`
/// when the group has no metadata to project.
fn group_metadata_fields(
    topic: &str,
    group: &GroupDef,
) -> anyhow::Result<Option<Vec<(String, TypeRef)>>> {
    let fields = union_metadata_fields(&group.topic_metadata);
    if fields.is_empty() {
        warn!("Topic group '{topic}' metadata is empty — no list query exposed");
        return Ok(None);
    }
    if fields.iter().any(|(name, _)| name == "values") {
        anyhow::bail!("topic group '{topic}' metadata key 'values' is reserved");
    }
    Ok(Some(fields))
}

/// A group's supporting object types, derived from its Pascal-case stem.
fn build_group_objects(
    name_prefix: &str,
    metadata_fields: &[(String, TypeRef)],
    topic: &str,
    payload: &Payload,
    group: &GroupDef,
) -> Vec<Type> {
    let item_type = format!("{name_prefix}Topic");
    let meta_type = format!("{name_prefix}Metadata");
    let values_type = payload_type_name(name_prefix, "Values");
    let value_meta_type = format!("{name_prefix}ValueMeta");

    let item_obj = [
        ("topic", TypeRef::named(TypeRef::STRING)),
        ("metadata", TypeRef::named(meta_type.as_str())),
        ("values", TypeRef::named(values_type.as_str())),
    ]
    .into_iter()
    .map(|(name, type_ref)| row_projection_field(name, type_ref))
    .fold(Object::new(item_type.as_str()), |obj, field| {
        obj.field(field)
    });

    let meta_obj = metadata_fields
        .iter()
        .map(|(name, type_ref)| row_projection_field(name, type_ref.clone()))
        .chain(once(row_projection_field(
            "values",
            TypeRef::named_list(value_meta_type.as_str()),
        )))
        .fold(Object::new(meta_type.as_str()), |obj, field| {
            obj.field(field)
        });

    let values_objects = payload_object(name_prefix, "Values", &payload.fields);

    let value_meta_obj = value_meta_descriptor_fields(topic, group)
        .fold(Object::new(value_meta_type.as_str()), |obj, field| {
            obj.field(field)
        });

    vec![item_obj.into(), meta_obj.into(), value_meta_obj.into()]
        .into_iter()
        .chain(values_objects)
        .collect()
}

/// Union of a group's field attribute keys across all its payload fields, in
/// stable order.
fn attribute_keys(group: &GroupDef) -> Vec<String> {
    group
        .field_attributes
        .values()
        .flat_map(|attributes| attributes.keys().cloned())
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect()
}

/// Descriptor fields for the `<Group>ValueMeta` object: the reserved `name`
/// plus every field attribute (e.g. `unit`) as a string field.
fn value_meta_descriptor_fields(topic: &str, group: &GroupDef) -> impl Iterator<Item = Field> {
    let group_id = topic.to_string();
    once(row_projection_field("name", TypeRef::named(TypeRef::STRING))).chain(
        attribute_keys(group)
            .into_iter()
            .filter_map(move |key| {
                let sanitized = sanitize_to_graphql_name(&key);
                if sanitized.is_empty() {
                    warn!(
                        "Skipping group '{group_id}' field attribute '{key}' with empty GraphQL name"
                    );
                    return None;
                }
                if sanitized == "name" {
                    warn!(
                        "Group '{group_id}' field attribute '{key}' collides with the reserved 'name' descriptor, skipping"
                    );
                    return None;
                }
                Some(row_projection_field(
                    &sanitized,
                    TypeRef::named(TypeRef::STRING),
                ))
            }),
    )
}

/// A row's bucket id for the `group_by` attribute, defaulting to
/// `"unknown"` when absent or not a string.
fn bucket_attribute<'a>(meta: &'a BTreeMap<String, JsonValue>, group_by: &'a str) -> &'a str {
    meta.get(group_by)
        .and_then(JsonValue::as_str)
        .unwrap_or("unknown")
}

/// Bucket a group's rows by their `group_by` attribute value; rows without
/// it land in the `"unknown"` bucket.
fn bucket_rows_by(group: &GroupDef) -> GroupedRows {
    group
        .topic_metadata
        .values()
        .map(|meta| bucket_attribute(meta, &group.group_by))
        .collect::<BTreeSet<_>>()
        .into_iter()
        .map(|attribute| {
            let rows = group
                .topic_metadata
                .iter()
                .filter(|(_, meta)| bucket_attribute(meta, &group.group_by) == attribute)
                .map(|(topic, meta)| (topic.clone(), meta.clone()))
                .collect();
            (attribute.to_string(), rows)
        })
        .collect()
}

/// The bucket object (`<stem>Bucket`): bucket `id` plus the bucket's group rows.
fn bucket_object(name_prefix: &str, rows_field: &str) -> Object {
    [
        ("id", TypeRef::named_nn(TypeRef::STRING)),
        (
            rows_field,
            TypeRef::named_list(format!("{name_prefix}Topic")),
        ),
    ]
    .into_iter()
    .map(|(name, type_ref)| row_projection_field(name, type_ref))
    .fold(
        Object::new(format!("{name_prefix}Bucket").as_str()),
        Object::field,
    )
}

/// Build one topic group's schema parts at its GraphQL `path`, whose last
/// segment is `query_field_name`: the merged `<group>: [<Group>Topic]` list
/// query with its supporting object types, and — when the group's metadata
/// declares `group_by` — grouped-by bucket queries. Returns `None` when the
/// group must be skipped entirely (no usable metadata);
pub(super) fn register_group_queries(
    query_field_name: &str,
    path: &GraphqlPath,
    topic: &str,
    payload: &Payload,
    group: &GroupDef,
    cache: &Arc<TopicCache>,
) -> anyhow::Result<Option<(Vec<Field>, Vec<Type>)>> {
    let Some((item_type, mut objects)) =
        member_types(query_field_name, path, topic, payload, group)?
    else {
        return Ok(None);
    };
    let value_meta_json = value_metadata_json(payload, group);
    let name_prefix = path_type_name(path);

    let (bucket_object, bucket_fields) = register_bucket_queries(
        query_field_name,
        &name_prefix,
        group,
        value_meta_json.clone(),
        cache,
    );

    objects.push(bucket_object.into());

    let mut fields = vec![group_query_field(
        query_field_name,
        &item_type,
        group,
        value_meta_json,
        cache.clone(),
    )];
    fields.extend(bucket_fields);

    Ok(Some((fields, objects)))
}

/// The name of the `<Group>Topic` type that lists a Group's Members at
/// `path`, whose last segment is `field_name`, with the object types it
/// needs; Query and Subscription share them. `None` when the Group has no
/// metadata to show.
pub(super) fn member_types(
    field_name: &str,
    path: &GraphqlPath,
    topic: &str,
    payload: &Payload,
    group: &GroupDef,
) -> anyhow::Result<Option<(String, Vec<Type>)>> {
    if payload.fields.is_empty() {
        anyhow::bail!("topic group '{topic}' has no payload fields");
    }
    if is_reserved_name(field_name) {
        anyhow::bail!("topic group '{topic}' resolves to a reserved query name '{field_name}'");
    }
    let Some(metadata_fields) = group_metadata_fields(topic, group)? else {
        warn!("No metadata for this group, ignoring");
        return Ok(None);
    };
    let name_prefix = path_type_name(path);
    let objects = build_group_objects(&name_prefix, &metadata_fields, topic, payload, group);
    Ok(Some((format!("{name_prefix}Topic"), objects)))
}

/// Build the grouped-by bucket schema parts: a `<stem>Buckets` list of
/// buckets plus a `<stem>Bucket(id)` singleton, enabled by a `group_by`
/// attribute in the group's metadata file. Field names derive from the
/// group's query field `rows_field`, type names from `name_prefix`.
#[expect(
    clippy::similar_names,
    reason = "bucket_field and buckets_field are the GraphQL field names"
)]
fn register_bucket_queries(
    rows_field: &str,
    name_prefix: &str,
    group: &GroupDef,
    value_meta_json: JsonValue,
    cache: &Arc<TopicCache>,
) -> (Object, Vec<Field>) {
    let group_stem = singular_group_stem(rows_field);
    let buckets_field = format!("{group_stem}Buckets");
    let bucket_field = format!("{group_stem}Bucket");

    let rows_field = rows_field.to_string();
    let bucket_type = format!("{name_prefix}Bucket");
    let buckets = bucket_rows_by(group);

    // `<stem>Buckets`: every bucket with its materialized group rows.
    let buckets_for_list = buckets.clone();
    let value_meta_for_list = value_meta_json.clone();
    let rows_for_list = rows_field.clone();
    let cache_for_list = cache.clone();
    let list_field = Field::new(
        buckets_field,
        TypeRef::named_list(bucket_type.clone()),
        move |_ctx| {
            let buckets = buckets_for_list.clone();
            let value_meta_json = value_meta_for_list.clone();
            let rows_field = rows_for_list.clone();
            let cache = cache_for_list.clone();
            async_graphql::dynamic::FieldFuture::new(async move {
                let values = bucket_rows_json(&buckets, &value_meta_json, &cache, &rows_field);
                let values = GraphQlValue::from_json(JsonValue::Array(values))?;
                Ok(Some(FieldValue::value(values)))
            })
        },
    );

    // `<stem>Bucket(id)`: a single bucket by id, resolving to `None` for
    // unknown ids.
    let value_meta_for_bucket = value_meta_json;
    let rows_for_bucket = rows_field.clone();
    let cache_for_bucket = cache.clone();
    let singleton_field = Field::new(bucket_field, TypeRef::named(bucket_type), move |ctx| {
        let buckets = buckets.clone();
        let value_meta_json = value_meta_for_bucket.clone();
        let rows_field = rows_for_bucket.clone();
        let cache = cache_for_bucket.clone();
        async_graphql::dynamic::FieldFuture::new(async move {
            let id = ctx.args.try_get("id")?.string()?;
            match buckets.get(id) {
                Some(rows) => {
                    let single = BTreeMap::from([(id.to_string(), rows.clone())]);
                    let values = bucket_rows_json(&single, &value_meta_json, &cache, &rows_field);
                    let bucket = values
                        .into_iter()
                        .next()
                        .map(GraphQlValue::from_json)
                        .transpose()?;
                    Ok(bucket.map(FieldValue::value))
                }
                None => Ok(None),
            }
        })
    })
    .argument(InputValue::new("id", TypeRef::named_nn(TypeRef::STRING)));

    (
        bucket_object(name_prefix, &rows_field),
        vec![list_field, singleton_field],
    )
}

/// A field resolver that returns the named key of its parent row object.
fn row_projection_field(name: &str, type_ref: TypeRef) -> Field {
    let key = Name::new(name);
    Field::new(name, type_ref, move |ctx| {
        let key = key.clone();
        async_graphql::dynamic::FieldFuture::new(async move {
            let parent = ctx.parent_value.try_to_value()?;
            let value = match parent {
                GraphQlValue::Object(map) => map.get(&key).cloned(),
                _ => None,
            };
            Ok(non_null(value).map(FieldValue::value))
        })
    })
}

/// The `<group>: [<Group>Topic]` query field.
///
/// Rows are materialized at resolution time: the metadata file enumerates
/// the concrete topics, static attributes come from that enumeration, and
/// live values come from the cache keyed by concrete topic.
fn group_query_field(
    query_field_name: &str,
    item_type: &str,
    group: &GroupDef,
    value_meta_json: JsonValue,
    cache: Arc<TopicCache>,
) -> Field {
    let metadata = group.topic_metadata.clone();
    Field::new(
        query_field_name,
        TypeRef::named_list(item_type),
        move |_ctx| {
            let entries = metadata.clone();
            let value_meta_json = value_meta_json.clone();
            let cache = cache.clone();
            async_graphql::dynamic::FieldFuture::new(async move {
                let rows = cached_rows(&entries, &value_meta_json, &cache);
                Ok(Some(FieldValue::value(GraphQlValue::from_json(rows)?)))
            })
        },
    )
}

/// Materialize bucket objects (`<Group>Bucket`: `{ id, <rows_key>: [row…] }`):
/// one per bucket id, each holding that bucket's group rows.
fn bucket_rows_json(
    buckets: &GroupedRows,
    value_meta_json: &JsonValue,
    cache: &TopicCache,
    rows_key: &str,
) -> Vec<JsonValue> {
    buckets
        .iter()
        .map(|(id, rows)| {
            let group_rows: Vec<JsonValue> = rows
                .iter()
                .map(|(topic, meta)| group_row(topic, meta, cache, Some(value_meta_json)))
                .collect();
            let mut bucket = serde_json::json!({ "id": id });
            bucket[rows_key] = JsonValue::Array(group_rows);
            bucket
        })
        .collect()
}

/// Every Member of a Group as a row, with its values as cached.
pub(super) fn cached_rows(
    members: &MetadataByTopic,
    value_meta_json: &JsonValue,
    cache: &TopicCache,
) -> JsonValue {
    members
        .iter()
        .map(|(topic, meta)| group_row(topic, meta, cache, Some(value_meta_json)))
        .collect()
}

/// Per-field descriptors for a group: camelCase GraphQL name plus every
/// field attribute (e.g. `unit`), keyed by sanitized name.
pub(super) fn value_metadata_json(payload: &Payload, group: &GroupDef) -> JsonValue {
    JsonValue::Array(
        payload
            .fields
            .keys()
            .map(|field_name| {
                let descriptors = group
                    .field_attributes
                    .get(field_name)
                    .into_iter()
                    .flatten()
                    .map(|(key, value)| {
                        (
                            sanitize_to_graphql_name(key),
                            JsonValue::String(value.clone()),
                        )
                    })
                    .filter(|(name, _)| !name.is_empty() && name != "name");

                JsonValue::Object(
                    once((
                        "name".to_string(),
                        JsonValue::String(sanitize_to_graphql_name(field_name)),
                    ))
                    .chain(descriptors)
                    .collect(),
                )
            })
            .collect(),
    )
}

/// Materialize one group row: topic + static metadata (with the live-field
/// descriptors injected under `metadata.values` when given) + live values.
pub(super) fn group_row(
    topic: &str,
    metadata: &BTreeMap<String, JsonValue>,
    cache: &TopicCache,
    value_meta: Option<&JsonValue>,
) -> JsonValue {
    let metadata_json: serde_json::Map<String, JsonValue> = metadata
        .iter()
        .map(|(key, value)| (sanitize_to_graphql_name(key), value.clone()))
        .chain(value_meta.map(|meta| ("values".to_string(), meta.clone())))
        .collect();

    let values_json = cache.get(topic).unwrap_or(JsonValue::Null);

    serde_json::json!({
        "topic": topic,
        "metadata": metadata_json,
        "values": values_json,
    })
}

/// Union of sanitized metadata keys across a group's entries, typed by the
/// first non-null value seen.
fn union_metadata_fields(
    entries: &BTreeMap<String, BTreeMap<String, JsonValue>>,
) -> Vec<(String, TypeRef)> {
    let mut fields: BTreeMap<String, Option<TypeRef>> = BTreeMap::new();
    for metadata in entries.values() {
        for (key, value) in metadata {
            let name = sanitize_to_graphql_name(key);
            let slot = fields.entry(name).or_insert(None);
            if slot.is_none() && !value.is_null() {
                *slot = Some(graphql_scalar_for_value(value));
            }
        }
    }
    fields
        .into_iter()
        .map(|(name, type_ref)| {
            (
                name,
                type_ref.unwrap_or_else(|| TypeRef::named(TypeRef::STRING)),
            )
        })
        .collect()
}

/// GraphQL scalar for an arbitrary JSON value.
fn graphql_scalar_for_value(value: &JsonValue) -> TypeRef {
    match value {
        JsonValue::Bool(_) => TypeRef::named(TypeRef::BOOLEAN),
        JsonValue::Number(_) => TypeRef::named(TypeRef::FLOAT),
        _ => TypeRef::named(TypeRef::STRING),
    }
}

/// Query-name stem for grouped-by (bucket) queries: the group's query field
/// name with the plural "s" of its final word dropped (`powerTags` →
/// `powerTag`), so bucket queries are exposed as `<stem>Buckets` /
/// `<stem>Bucket`.
fn singular_group_stem(query_field_name: &str) -> &str {
    query_field_name
        .strip_suffix('s')
        .unwrap_or(query_field_name)
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeMap;

    use super::*;
    use crate::api_model::{
        Api, Direction, FieldDef, FieldType, MetadataByTopic, Spec, TopicDef, TopicKind,
    };
    use crate::graphql::build_schema;
    use crate::topic_map::TopicMap;
    use serde_json::json;

    fn api(topics: Vec<TopicDef>) -> Api {
        Api::new(vec![
            Spec::new(String::new(), topics, TopicMap::new()).unwrap(),
        ])
    }

    fn power_tag_group(metadata: MetadataByTopic) -> Vec<TopicDef> {
        vec![TopicDef {
            topic: "power-tags/+/+".to_string(),
            payload: Some(Payload {
                name: "payload".to_string(),
                fields: BTreeMap::from([
                    (
                        "active_power_total".to_string(),
                        FieldDef::nullable(FieldType::Float),
                    ),
                    (
                        "current_a".to_string(),
                        FieldDef::nullable(FieldType::Float),
                    ),
                ]),
            }),
            operation: Direction::Send,
            ttl_secs: None,
            setter: None,
            kind: TopicKind::Group(GroupDef {
                field_attributes: BTreeMap::from([
                    (
                        "active_power_total".to_string(),
                        BTreeMap::from([("unit".to_string(), "W".to_string())]),
                    ),
                    (
                        "current_a".to_string(),
                        BTreeMap::from([("unit".to_string(), "A".to_string())]),
                    ),
                ]),
                topic_metadata: metadata,
                group_by: "panel".to_string(),
            }),
        }]
    }

    fn power_tag_metadata() -> MetadataByTopic {
        serde_json::from_value(json!({
            "power-tags/10P1/test-consumer": {
                "panel": "10P1",
                "slug": "test-consumer",
                "component": "150F01",
                "consumer": "TEST CONSUMER"
            },
            "power-tags/10P2/no-data":  {
                "component": "151F01", "slug": "no-data"
            }
        }))
        .unwrap()
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_group_list_returns_metadata_and_values() {
        let cache = Arc::new(TopicCache::new());
        cache.insert(
            "power-tags/10P1/test-consumer",
            json!({"active_power_total": 42.0}),
        );
        let schema =
            build_schema(&api(power_tag_group(power_tag_metadata())), &cache, None).unwrap();

        let response = schema
            .execute(
                "{ powerTags { topic \
                 metadata { panel component consumer values { name unit } } \
                 values { activePowerTotal } } }",
            )
            .await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();
        let rows = data["powerTags"].as_array().unwrap();
        assert_eq!(rows.len(), 2);

        assert_eq!(rows[0]["topic"], json!("power-tags/10P1/test-consumer"));
        assert_eq!(rows[0]["metadata"]["panel"], json!("10P1"));
        assert_eq!(rows[0]["metadata"]["component"], json!("150F01"));
        assert_eq!(rows[0]["metadata"]["consumer"], json!("TEST CONSUMER"));
        assert_eq!(
            rows[0]["metadata"]["values"],
            json!([
                {"name": "activePowerTotal", "unit": "W"},
                {"name": "currentA", "unit": "A"}
            ])
        );
        assert_eq!(rows[0]["values"]["activePowerTotal"], json!(42.0));

        // Second row has no cached MQTT data: static fields present, live null
        assert_eq!(rows[1]["topic"], json!("power-tags/10P2/no-data"));
        assert_eq!(rows[1]["metadata"]["panel"], json!(null));
        assert_eq!(rows[1]["metadata"]["component"], json!("151F01"));
        assert_eq!(rows[1]["values"]["activePowerTotal"], json!(null));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_group_below_a_branch_is_named_by_its_last_path_segment() {
        let mut topics = power_tag_group(
            serde_json::from_value(json!({
                "marpower/fuel/a/middle/b": { "panel": "10P1" }
            }))
            .unwrap(),
        );
        topics[0].topic = "marpower/fuel/+/middle/+".to_string();
        let schema = build_schema(&api(topics), &Arc::new(TopicCache::new()), None).unwrap();

        let response = schema
            .execute("{ marpower { fuel { topic } fuelBuckets { id fuel { topic } } } }")
            .await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();
        assert_eq!(
            data["marpower"]["fuel"][0]["topic"],
            json!("marpower/fuel/a/middle/b")
        );
        assert_eq!(data["marpower"]["fuelBuckets"][0]["id"], json!("10P1"));
        assert!(schema.sdl().contains("type QueryMarpowerFuelTopic"));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_group_without_mqtt_data_serves_static() {
        let schema = build_schema(
            &api(power_tag_group(power_tag_metadata())),
            &Arc::new(TopicCache::new()),
            None,
        )
        .unwrap();

        let response = schema
            .execute("{ powerTags { metadata { component slug } } }")
            .await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();
        let rows = data["powerTags"].as_array().unwrap();
        assert_eq!(rows.len(), 2);
        assert_eq!(rows[0]["metadata"]["component"], json!("150F01"));
        assert_eq!(rows[0]["metadata"]["slug"], json!("test-consumer"));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_group_without_metadata_omits_query_field() {
        // Without metadata there is no enumeration source, so no list field
        // (empty object types would be invalid GraphQL).
        let err = build_schema(
            &api(power_tag_group(BTreeMap::new())),
            &Arc::new(TopicCache::new()),
            None,
        )
        .unwrap_err();

        assert!(err.to_string().contains("Query has no queryable children"));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_group_live_values_expire_to_null() {
        let per_topic = [("power-tags/10P1/test-consumer".to_string(), 0u64)]
            .into_iter()
            .collect();
        let cache = Arc::new(TopicCache::with_ttl(60, per_topic));
        cache.insert("power-tags/10P1/test-consumer", json!({"current_a": 1.0}));
        let schema =
            build_schema(&api(power_tag_group(power_tag_metadata())), &cache, None).unwrap();

        let response = schema
            .execute("{ powerTags { values { currentA } } }")
            .await;
        let data: serde_json::Value = response.data.into_json().unwrap();
        // An expired Member has no values at all, not values that are all null.
        assert_eq!(data["powerTags"][0]["values"], json!(null));

        // A topic without a zero-TTL override keeps serving its cached value
        cache.insert("power-tags/10P2/no-data", json!({"current_a": 2.5}));
        let response = schema
            .execute("{ powerTags { values { currentA } } }")
            .await;
        let data: serde_json::Value = response.data.into_json().unwrap();
        assert_eq!(data["powerTags"][1]["values"]["currentA"], json!(2.5));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_power_tag_bucket_grouping() {
        // `group_by: "panel"` on the group's metadata file enables bucket queries.
        let metadata = power_tag_metadata();
        // metadata[0].group_by = Some("panel".to_string());
        let cache = Arc::new(TopicCache::new());
        cache.insert(
            "power-tags/10P1/test-consumer",
            json!({"active_power_total": 42.0}),
        );
        let schema = build_schema(&api(power_tag_group(metadata)), &cache, None).unwrap();

        let response = schema
            .execute(
                "{ powerTagBuckets { id powerTags { topic values { activePowerTotal } } } \
                 powerTagBucket(id: \"10P1\") { id powerTags { topic } } }",
            )
            .await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();

        // Entries without the `group_by` attribute land in the "unknown" bucket.
        let buckets = data["powerTagBuckets"].as_array().unwrap();
        assert_eq!(buckets.len(), 2);
        assert_eq!(buckets[0]["id"], json!("10P1"));
        assert_eq!(
            buckets[0]["powerTags"][0]["topic"],
            json!("power-tags/10P1/test-consumer")
        );
        assert_eq!(
            buckets[0]["powerTags"][0]["values"]["activePowerTotal"],
            json!(42.0)
        );
        assert_eq!(buckets[1]["id"], json!("unknown"));
        assert_eq!(
            buckets[1]["powerTags"][0]["topic"],
            json!("power-tags/10P2/no-data")
        );

        assert_eq!(
            data["powerTagBucket"]["powerTags"][0]["topic"],
            json!("power-tags/10P1/test-consumer")
        );

        // Unknown bucket ids resolve to null.
        let response = schema
            .execute("{ powerTagBucket(id: \"nope\") { id } }")
            .await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();
        assert_eq!(data["powerTagBucket"], json!(null));
    }

    #[tokio::test]
    #[test_log::test]
    async fn test_grouped_by_queries_are_generic() {
        // Any group whose metadata file declares `group_by` gains grouped
        // queries — the names derive from group + attribute, not from a
        // hardcoded domain.
        let metadata = serde_json::from_value(json!({
            "fuel-tags/T01/test-consumer": {
                "tank": "T01",
                "slug": "test-consumer",
                "component": "150F01",
                "consumer": "TEST CONSUMER"
            },
            "fuel-tags/T02/no-data":  {
                "component": "151F01", "slug": "no-data"
            }
        }))
        .unwrap();

        let mut topic = power_tag_group(metadata)[0].clone();
        topic.topic = "fuel-tags/+/+".to_string();
        let TopicKind::Group(group) = &mut topic.kind else {
            unreachable!()
        };
        group.group_by = "tank".to_string();

        let cache = Arc::new(TopicCache::new());
        let schema = build_schema(&api(vec![topic]), &cache, None).unwrap();

        let response = schema
            .execute(
                "{ fuelTagBuckets { id fuelTags { topic } } \
                 fuelTagBucket(id: \"T01\") { id } }",
            )
            .await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();

        // Entries without a `tank` attribute land in the "unknown" bucket.
        let buckets = data["fuelTagBuckets"].as_array().unwrap();
        assert_eq!(buckets.len(), 2);
        assert_eq!(buckets[0]["id"], json!("T01"));
        assert_eq!(
            buckets[0]["fuelTags"][0]["topic"],
            json!("fuel-tags/T01/test-consumer")
        );
        assert_eq!(buckets[1]["id"], json!("unknown"));
        assert_eq!(data["fuelTagBucket"]["id"], json!("T01"));
    }

    #[tokio::test]
    async fn test_group_with_capitals_in_a_row_refers_to_its_values_type() {
        // `x-y` gives the prefix `XY`, which pascal-casing again would turn
        // into `Xy`: the `values` field must name the type as registered.
        let metadata = serde_json::from_value(json!({"x-y/1": {"panel": "10P1"}})).unwrap();
        let mut topics = power_tag_group(metadata);
        topics[0].topic = "x-y/+".to_string();

        let cache = Arc::new(TopicCache::new());
        cache.insert("x-y/1", json!({"current_a": 1.5}));
        let schema = build_schema(&api(topics), &cache, None).unwrap();

        let response = schema.execute("{ xY { values { currentA } } }").await;
        assert!(response.errors.is_empty(), "{:?}", response.errors);
        let data: serde_json::Value = response.data.into_json().unwrap();
        assert_eq!(data["xY"][0]["values"]["currentA"], json!(1.5));
    }
}

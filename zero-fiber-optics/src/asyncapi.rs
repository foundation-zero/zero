use crate::config::UdpChannels;
use crate::layout::{topic_segment, TopicMap};
use anyhow::{bail, Result};
use roas_asyncapi::v3_0::{
    Channel, Components, Document, Info, Message, Operation, OperationAction, RefOr, Reference,
    Schema, SchemaOrMultiFormat, SchemaType, SubSchema,
};
use std::collections::BTreeMap;

/// How long the MQTT GraphQL API serves a value after its last message, then null.
const MESSAGE_TTL: &str = "30s";

/// Dynamically build an AsyncAPI 3.0.0 schema from the loaded configuration.
///
/// Each port channel publishes one packet object under `{prefix}/{channel_name}`.
/// Object properties are keyed by resolved topic segment (override first, kebab-case fallback).
///
/// Fails on a unit that has no UCUM code in [`ucum_unit`].
pub fn build_schema(config: &UdpChannels, prefix: &str, topic_map: &TopicMap) -> Result<Document> {
    let mut channels = BTreeMap::new();
    let mut operations = BTreeMap::new();
    let mut messages = BTreeMap::new();

    for port in &config.ports {
        let topic = format!("{}/{}", prefix, port.channel);
        let message_id = message_name(&port.channel, "packet");
        let mut properties = BTreeMap::new();
        let mut required = Vec::new();

        for var in &port.variables {
            let topic_seg = topic_segment(topic_map, &var.name);
            if !required.contains(&topic_seg) {
                required.push(topic_seg.clone());
            }
            properties.insert(
                topic_seg,
                scalar_schema(
                    var_type_to_schema_type(&var.var_type),
                    None,
                    var.units.as_deref().map(ucum_unit).transpose()?.flatten(),
                ),
            );

            // Expand individual bits for bit-register variables
            if var.var_type.ends_with("BitBoolRegister") {
                for bit in &var.bits {
                    let bit_seg = topic_segment(topic_map, &bit.name);
                    if !required.contains(&bit_seg) {
                        required.push(bit_seg.clone());
                    }
                    properties.insert(
                        bit_seg,
                        scalar_schema(
                            "boolean",
                            Some(format!("Bit {} of {}", bit.num, var.name)),
                            None,
                        ),
                    );
                }
            }
        }

        channels.insert(
            topic.clone(),
            RefOr::Item(Channel {
                address: Some(Some(topic.clone())),
                messages: BTreeMap::from([(
                    message_id.clone(),
                    RefOr::Reference(reference(&format!("#/components/messages/{message_id}"))),
                )]),
                ..Channel::default()
            }),
        );
        operations.insert(
            operation_name("send", &port.channel, "packet"),
            RefOr::Item(send_operation(&topic, &message_id)),
        );
        let description = format!("Packet payload for channel {}", port.channel);
        messages.insert(
            message_id.clone(),
            RefOr::Item(Message {
                name: Some(message_id),
                description: Some(description.clone()),
                content_type: Some("application/json".to_string()),
                extensions: Some(BTreeMap::from([(
                    "x-ttl".to_string(),
                    serde_json::Value::String(MESSAGE_TTL.to_string()),
                )])),
                payload: Some(RefOr::Item(SchemaOrMultiFormat::Schema(Box::new(Schema {
                    schema_type: Some(SchemaType::Single("object".to_string())),
                    description: Some(description),
                    properties,
                    required,
                    ..Schema::default()
                })))),
                ..Message::default()
            }),
        );
    }

    Ok(Document {
        info: Info {
            title: "Zero Fiber Optics".to_string(),
            version: "0.1.0".to_string(),
            description: Some("Auto-generated AsyncAPI schema from port configuration".to_string()),
            ..Info::default()
        },
        channels,
        operations,
        components: Some(Components {
            messages,
            ..Components::default()
        }),
        ..Document::default()
    })
}

/// The service publishes on the topic, so the MQTT GraphQL API serves it read-only.
fn send_operation(topic: &str, message_name: &str) -> Operation {
    Operation {
        action: OperationAction::Send,
        channel: reference(&format!("#/channels/{}", pointer_token(topic))),
        messages: vec![reference(&format!("#/components/messages/{message_name}"))],
        ..Operation::default()
    }
}

/// `key` as a JSON Pointer token (RFC 6901): a `$ref` splits on every `/`,
/// so one inside the key is written `~1`.
fn pointer_token(key: &str) -> String {
    key.replace('~', "~0").replace('/', "~1")
}

fn reference(target: &str) -> Reference {
    Reference {
        reference: target.to_string(),
    }
}

fn scalar_schema(schema_type: &str, description: Option<String>, unit: Option<&str>) -> SubSchema {
    SubSchema::Schema(Box::new(RefOr::Item(Schema {
        schema_type: Some(SchemaType::Single(schema_type.to_string())),
        description,
        extensions: unit.map(|unit| {
            BTreeMap::from([(
                "x-unit".to_string(),
                serde_json::Value::String(unit.to_string()),
            )])
        }),
        ..Schema::default()
    })))
}

/// The UCUM code of a unit as `config.xml` writes it, or `None` for the time fields' formats.
fn ucum_unit(config_unit: &str) -> Result<Option<&'static str>> {
    Ok(match config_unit {
        "T" => Some("t"),
        "T.m" => Some("t.m"),
        "um/m" => Some("um/m"),
        "degC" => Some("Cel"),
        "%" => Some("%"),
        "m" => Some("m"),
        "mm" => Some("mm"),
        "hhmmss.ms" | "yyyymmdd" => None,
        other => bail!("unit '{other}' has no UCUM code in ucum_unit"),
    })
}

fn message_name(channel: &str, variable: &str) -> String {
    let raw = format!("{channel}_{variable}");
    raw.chars()
        .map(|ch| if ch.is_ascii_alphanumeric() { ch } else { '_' })
        .collect()
}

fn operation_name(action: &str, channel: &str, variable: &str) -> String {
    message_name(&format!("{action}_{channel}"), variable)
}

fn var_type_to_schema_type(var_type: &str) -> &'static str {
    match var_type {
        "CounterU32" | "SignedInt8" | "SignedInt16" | "SignedInt32" | "SignedInt64"
        | "UnSignedInt8" | "UnSignedInt16" | "UnSignedInt32" | "UnSignedInt64"
        | "8BitBoolRegister" | "16BitBoolRegister" | "32BitBoolRegister" => "integer",
        "Float" | "Double" => "number",
        _ => "string",
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::config::{Bit, Port, UdpChannels, Var};
    use roas_asyncapi::v3_0::Resolution;
    use serde_json::Value;

    fn make_var(name: &str, var_type: &str, units: Option<&str>, bits: Vec<Bit>) -> Var {
        Var {
            num: None,
            var_type: var_type.to_string(),
            units: units.map(str::to_string),
            factor: None,
            offset: None,
            decimals: None,
            class: None,
            tags: None,
            description: None,
            name: name.to_string(),
            bits,
        }
    }

    #[test]
    fn build_schema_creates_packet_channel_with_object_payload() {
        let cfg = UdpChannels {
            ip: "127.0.0.1".to_string(),
            ports: vec![Port {
                numport: 50000,
                channel: "FiberA".to_string(),
                frequency: None,
                mode: None,
                variables: vec![
                    make_var("Load", "Float", Some("T"), vec![]),
                    make_var(
                        "Flags",
                        "8BitBoolRegister",
                        None,
                        vec![
                            Bit {
                                num: 0,
                                name: "Alarm".to_string(),
                            },
                            Bit {
                                num: 2,
                                name: "LinkUp".to_string(),
                            },
                        ],
                    ),
                ],
            }],
        };

        let mut topic_map = TopicMap::new();
        topic_map.insert("Load".to_string(), "load-tonnes".to_string());
        topic_map.insert("Alarm".to_string(), "alarm-active".to_string());

        let schema = serde_json::to_value(
            build_schema(&cfg, "telemetry", &topic_map).expect("schema should build"),
        )
        .expect("schema should serialize");
        let channels = schema["channels"]
            .as_object()
            .expect("schema should contain channels");
        assert!(channels.contains_key("telemetry/FiberA"));
        assert_eq!(channels.len(), 1);

        let message = &schema["components"]["messages"]["FiberA_packet"];
        assert_eq!(message["x-ttl"], Value::String("30s".to_string()));
        let payload = &message["payload"];
        assert_eq!(payload["type"], Value::String("object".to_string()));
        assert_eq!(
            payload["properties"]["load-tonnes"]["type"],
            Value::String("number".to_string())
        );
        assert_eq!(
            payload["properties"]["flags"]["type"],
            Value::String("integer".to_string())
        );
        assert_eq!(
            payload["properties"]["alarm-active"]["type"],
            Value::String("boolean".to_string())
        );
        assert_eq!(
            payload["properties"]["link-up"]["type"],
            Value::String("boolean".to_string())
        );
        assert_eq!(
            payload["properties"]["load-tonnes"]["x-unit"],
            Value::String("t".to_string())
        );
        assert_eq!(
            payload["properties"]["load-tonnes"]["description"],
            Value::Null
        );
        assert_eq!(payload["properties"]["flags"]["x-unit"], Value::Null);

        let operation = &schema["operations"]["send_FiberA_packet"];
        assert_eq!(operation["action"], Value::String("send".to_string()));
    }

    #[test]
    fn operation_channel_reference_resolves_to_the_topic() {
        let cfg = UdpChannels {
            ip: "127.0.0.1".to_string(),
            ports: vec![Port {
                numport: 50000,
                channel: "values".to_string(),
                frequency: None,
                mode: None,
                variables: vec![],
            }],
        };

        let schema =
            build_schema(&cfg, "fiber-optics", &TopicMap::new()).expect("schema should build");
        let Some(RefOr::Item(operation)) = schema.operations.get("send_values_packet") else {
            panic!("send operation should be inline");
        };
        let Resolution::Found(channel) = schema.resolve_channel(&operation.channel) else {
            panic!("channel reference should resolve");
        };
        assert_eq!(
            channel.address,
            Some(Some("fiber-optics/values".to_string()))
        );
    }

    #[test]
    fn pointer_token_escapes_tilde_before_slash() {
        assert_eq!(pointer_token("a~b/c"), "a~0b~1c");
    }

    #[test]
    fn build_schema_fails_on_a_unit_without_ucum_code() {
        let cfg = UdpChannels {
            ip: "127.0.0.1".to_string(),
            ports: vec![Port {
                numport: 50000,
                channel: "values".to_string(),
                frequency: None,
                mode: None,
                variables: vec![make_var("Power", "Float", Some("W"), vec![])],
            }],
        };

        let error = build_schema(&cfg, "fiber-optics", &TopicMap::new())
            .expect_err("an unmapped unit should fail");
        assert!(error.to_string().contains("'W'"));
    }

    #[test]
    fn ucum_unit_maps_config_units() {
        assert_eq!(ucum_unit("T").expect("mapped"), Some("t"));
        assert_eq!(ucum_unit("degC").expect("mapped"), Some("Cel"));
        assert_eq!(ucum_unit("hhmmss.ms").expect("mapped"), None);
    }

    #[test]
    fn var_type_to_schema_type_maps_expected_types() {
        assert_eq!(var_type_to_schema_type("SignedInt16"), "integer");
        assert_eq!(var_type_to_schema_type("UnSignedInt64"), "integer");
        assert_eq!(var_type_to_schema_type("Float"), "number");
        assert_eq!(var_type_to_schema_type("Double"), "number");
        assert_eq!(var_type_to_schema_type("8BitBoolRegister"), "integer");
        assert_eq!(var_type_to_schema_type("UnknownType"), "string");
    }
}

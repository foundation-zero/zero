"""MQTT publisher: registers FastStream publishers and dispatches payloads."""

import asyncio
import re
from collections.abc import Sequence
from datetime import datetime
from typing import TYPE_CHECKING, Any, Protocol, cast, override

from faststream._internal.broker.registrator import Registrator
from faststream.mqtt import MQTTBroker, QoS
from faststream.mqtt.path import build_mqtt_address
from faststream.mqtt.publisher.config import (
    MQTTPublisherConfig,
    MQTTPublisherSpecificationConfig,
)
from faststream.mqtt.publisher.specification import MQTTPublisherSpecification
from faststream.mqtt.publisher.usecase import MQTTPublisher
from pydantic import BaseModel, Field, create_model
from pydantic_core import to_jsonable_python

from zero_modbus_bridge.io import ModbusTopic

if TYPE_CHECKING:
    from faststream.mqtt.broker.config import MQTTBrokerConfig
    from faststream.specification.schema import PublisherSpec

import structlog

logger = structlog.stdlib.get_logger(__name__)


TIMESTAMP_FIELD = "TimeStamp"


def with_timestamp[T: BaseModel](model: type[T]) -> type[T]:
    """Subclass of ``model`` that also declares the wire ``TimeStamp`` field.

    Only used to describe the payload (AsyncAPI): the value itself is added by
    ``timestamped_body`` at publish time. Vector reads ``TimeStamp`` exactly
    (not ``timestamp``) as the event time.
    """
    return create_model(
        model.__name__,
        __base__=model,
        __module__=model.__module__,
        timestamp=(
            datetime,
            Field(
                alias=TIMESTAMP_FIELD,
                description="Time of the Modbus read, ISO 8601 UTC.",
            ),
        ),
    )


def timestamped_body(payload: BaseModel, read_at: datetime) -> dict[str, Any]:
    """JSON-ready message body: ``payload`` plus ``TimeStamp`` set to ``read_at``."""
    if read_at.tzinfo is None:
        raise ValueError("read_at must be timezone-aware")
    return {
        **to_jsonable_python(payload, by_alias=True),
        TIMESTAMP_FIELD: to_jsonable_python(read_at),
    }


def _register(broker: MQTTBroker, publisher: MQTTPublisher) -> None:
    """Register a pre-built publisher via the base registrator."""
    Registrator.publisher(cast("Registrator[Any, Any]", broker), publisher)


class TopicPublisher(Protocol):
    """Minimal publisher contract the bridge depends on."""

    async def publish(self, topic: str, payload: BaseModel, read_at: datetime) -> None:
        """Publish ``payload``, read at ``read_at``, on ``topic``."""
        ...


class MappingPublisher:
    """Wraps a ``TopicPublisher`` to map read-model payloads to publish-model payloads.

    Keeps ``ModbusBridge`` generic - reading uses ``AnnotationModbusTopic`` with
    ``ModbusField`` metadata, publishing uses a separate MQTT schema. The bridge
    still loops ``read_all()->publish()`` unchanged; the mapper runs inside the
    publisher.
    """

    def __init__(
        self,
        inner: TopicPublisher,
        mapper: Any,
    ) -> None:
        self._inner = inner
        self._mapper = mapper
        self._mappers: dict[str, Any] | None = (
            mapper if isinstance(mapper, dict) else None
        )

    async def publish(self, topic: str, payload: BaseModel, read_at: datetime) -> None:
        """Map ``payload`` then delegate to ``inner``."""
        if self._mappers is not None:
            fn = self._mappers.get(topic)
            mapped = fn(payload) if fn is not None else payload
        else:
            mapped = self._mapper(payload)
        await self._inner.publish(topic, mapped, read_at)


class MqttPublisher:
    """Wraps FastStream topic publishers for a set of ModbusTopics.

    Call ``register_publishers`` once per broker to create all publishers,
    then ``publish(topic, payload, read_at)`` to send a JSON payload.
    """

    def __init__(
        self,
        broker: MQTTBroker,
        topics: Sequence[ModbusTopic[BaseModel]],
        *,
        schemas: dict[str, type[BaseModel]] | None = None,
    ) -> None:
        self._publishers = self.register_publishers(broker, topics, schemas)

    @staticmethod
    def register_publishers(
        broker: MQTTBroker,
        topics: Sequence[ModbusTopic[BaseModel]],
        schemas: dict[str, type[BaseModel]] | None = None,
    ) -> dict[str, MQTTPublisher]:
        """Register one FastStream publisher per topic, return ``topic→publisher`` dict.

        ``schemas`` overrides the AsyncAPI payload schema per topic; by
        default each publisher declares its topic's own model.
        """
        publishers: dict[str, MQTTPublisher] = {}
        for topic in topics:
            publisher = broker.publisher(
                topic.topic,
                schema=with_timestamp((schemas or {}).get(topic.topic, topic.model)),
                qos=QoS.AT_LEAST_ONCE,
                description=f"Modbus data for {topic.topic}",
            )
            publishers[topic.topic] = publisher
        return publishers

    async def publish(self, topic: str, payload: BaseModel, read_at: datetime) -> None:
        """Publish a JSON payload, stamped with ``read_at``, to a registered topic."""
        if publisher := self._publishers.get(topic):
            await publisher.publish(timestamped_body(payload, read_at))
        else:
            logger.warning("No publisher for topic", topic=topic)


class ParametrizedPublisherSpecification(MQTTPublisherSpecification):
    """AsyncAPI schema for a parametrized topic template.

    FastStream derives the channel key, address and bindings from the schema
    dict returned by ``get_schema`` — the key doubles as the address. Passing
    the ``{param}`` template as the title therefore yields a channel whose
    address *is* the template; this subclass only rewrites the MQTT binding
    topic to its wildcard form.
    """

    def __init__(
        self,
        _outer_config: MQTTBrokerConfig,
        specification_config: MQTTPublisherSpecificationConfig,
        wildcard_topic: str,
    ) -> None:
        super().__init__(
            _outer_config=_outer_config, specification_config=specification_config
        )
        self._wildcard_topic = wildcard_topic

    @override
    def get_schema(self) -> dict[str, PublisherSpec]:
        schema = super().get_schema()
        for publisher_spec in schema.values():
            if (
                publisher_spec.bindings is not None
                and publisher_spec.bindings.mqtt is not None
            ):
                publisher_spec.bindings.mqtt.topic = self._wildcard_topic
        return schema


class ParametrizedMQTTPublisher(MQTTPublisher):
    """Publisher for a parametrized topic family (`power-tags/{panel}/{slug}`).

    A real ``MQTTPublisher`` subclass: it is registered on the broker like any
    other publisher, and its specification emits a single AsyncAPI channel for
    the whole template (address = template, mqtt binding = wildcard pattern).
    Publishing goes through concrete per-topic publishers created lazily and
    validated against the declared parameter enums.

    Unlike a stock ``MQTTPublisher``, ``publish`` takes ``(topic, payload)``
    matching the bridge's ``TopicPublisher`` contract — it deliberately
    shadows the FastStream signature. The channel cannot carry a
    ``parameters`` block (the upstream AsyncAPI model has no such field yet),
    so consumers derive parameters from the channel address.
    """

    _broker: MQTTBroker

    def __init__(
        self,
        *,
        broker_config: MQTTBrokerConfig,
        template: str,
        parameters: dict[str, dict[str, Any]],
        qos: QoS = QoS.AT_LEAST_ONCE,
        retain: bool = False,
        description: str | None = None,
        schema: type[BaseModel] | None = None,
    ) -> None:
        names = re.findall(r"\{([^{}]+)\}", template)
        if set(names) != set(parameters):
            raise ValueError(
                f"Template placeholders {sorted(names)} do not match "
                f"parameters {sorted(parameters)}"
            )

        # The title must be the template itself: FastStream uses the schema
        # dict key as both channel key and address.
        super().__init__(
            MQTTPublisherConfig(
                address=build_mqtt_address(template),
                qos=qos,
                retain=retain,
                headers=None,
                _outer_config=broker_config,
            ),
            ParametrizedPublisherSpecification(
                broker_config,
                MQTTPublisherSpecificationConfig(
                    address=build_mqtt_address(template),
                    qos=qos,
                    retain=retain,
                    schema_=with_timestamp(schema) if schema is not None else None,
                    title_=template,
                    description_=description,
                    include_in_schema=True,
                ),
                wildcard_topic=re.sub(r"\{[^{}]+\}", "+", template),
            ),
        )
        self._broker_config = broker_config
        self._parameters = parameters
        self._cache: dict[str, MQTTPublisher] = {}
        self._lock = asyncio.Lock()

    @property
    def parameters(self) -> dict[str, dict[str, Any]]:
        """Parameter enums declared for the topic family."""
        return self._parameters

    @classmethod
    def create(
        cls,
        broker: MQTTBroker,
        template: str,
        *,
        parameters: dict[str, dict[str, Any]],
        qos: QoS = QoS.AT_LEAST_ONCE,
        retain: bool = False,
        description: str | None = None,
        schema: type[BaseModel] | None = None,
    ) -> ParametrizedMQTTPublisher:
        """Build the publisher and register it on ``broker``."""
        publisher = cls(
            broker_config=cast("MQTTBrokerConfig", broker.config),
            template=template,
            parameters=parameters,
            qos=qos,
            retain=retain,
            description=description,
            schema=schema,
        )
        # Kept for lazily registering the concrete per-topic publishers.
        publisher._broker = broker
        _register(broker, publisher)
        return publisher

    def _match(self, topic: str) -> dict[str, str] | None:
        """Resolve a concrete topic against the template, validating enums."""
        parts = re.split(r"(\{[^{}]+\})", self.topic)
        pattern = "".join(
            f"(?P<{part[1:-1]}>[^/]+)" if part.startswith("{") else re.escape(part)
            for part in parts
        )
        match = re.fullmatch(pattern, topic)
        if match is None:
            return None

        values = match.groupdict()
        for name, spec in self._parameters.items():
            allowed = spec.get("enum")
            if allowed is not None and values.get(name) not in allowed:
                return None
        return values

    @override
    async def publish(  # pyrefly: ignore[bad-override]
        self, topic: str, payload: BaseModel, read_at: datetime
    ) -> None:
        """Publish to the concrete topic, creating its publisher on first use."""
        if self._match(topic) is None:
            logger.warning("No publisher for topic", topic=topic)
            return

        async with self._lock:
            publisher = self._cache.get(topic)
            if publisher is None:
                publisher = MQTTPublisher(
                    MQTTPublisherConfig(
                        address=build_mqtt_address(topic),
                        qos=self.qos,
                        retain=self.retain,
                        headers=None,
                        _outer_config=self._outer_config,
                    ),
                    MQTTPublisherSpecification(
                        _outer_config=self._outer_config,
                        specification_config=MQTTPublisherSpecificationConfig(
                            address=build_mqtt_address(topic),
                            qos=self.qos,
                            retain=self.retain,
                            schema_=None,
                            title_=None,
                            description_=None,
                            include_in_schema=False,
                        ),
                    ),
                )
                _register(self._broker, publisher)
                self._cache[topic] = publisher
        await publisher.publish(timestamped_body(payload, read_at))


def finalize_parametrized_spec(
    doc: dict[str, Any], parameters: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    """Post-process a generated spec for `{param}` channels FastStream can't express.

    Two upstream gaps, both specific to `{param}` channel names:

    - ``$ref`` pointers are percent-encoded while component/channel map keys
      keep the raw braces, so ref resolution by exact string match fails.
    - channel ``parameters`` are never emitted: the field is still a TODO in
      FastStream's AsyncAPI channel models (native support is in progress
      upstream), and it cannot be injected by subclassing because the spec
      generator constructs ``Channel`` directly. Since ``Channel`` permits
      extra fields, attaching them here yields conforming output; drop this
      once FastStream emits parameters natively.
    """
    _decode_braced_refs(doc)

    for channel in doc.get("channels", {}).values():
        if "{" in channel.get("address", ""):
            channel["parameters"] = parameters
    return doc


def _decode_braced_refs(node: Any) -> None:
    """Decode percent-encoded braces in every ``$ref`` string under ``node``."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref" and isinstance(value, str):
                node[key] = value.replace("%7B", "{").replace("%7D", "}")
            else:
                _decode_braced_refs(value)
    elif isinstance(node, list):
        for item in node:
            _decode_braced_refs(item)

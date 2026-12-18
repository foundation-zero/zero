from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from types import NoneType, UnionType
from typing import Annotated, Any, Literal, Union, get_args, get_origin, override

from more_itertools import one
from pydantic.fields import ComputedFieldInfo, FieldInfo

from thrs.input_output.base import (
    CombinedValues,
    ComponentType,
    ThrsValues,
    get_component_type,
    get_links,
    get_yard_tag,
)
from thrs.orchestration.comms import (
    ControlChannels,
    DirectivesChannels,
    DirectMqttMapping,
    MergedModuleMqttMapping,
    ModuleMqttMapping,
    MqttConnector,
    MqttReceiveMapping,
    MqttSendMapping,
    PartialMqttMapping,
    SimulationChannels,
)
from thrs.orchestration.config import Config
from thrs.runtime.descriptions.simulation import Mode

Direction = Literal["send", "receive"]


@dataclass
class TopicMapping:
    topic: str
    payload_type: type[ThrsValues]
    direction: Direction
    component_type: ComponentType
    retain: bool = False
    yard_tag: str | None = None
    links: dict[str, Any] | None = None


def _strip_none(annotation: Any) -> Any:
    if get_origin(annotation) == Annotated:
        annotation = get_args(annotation)[0]

    if get_origin(annotation) in (UnionType, Union):
        return one(a for a in get_args(annotation) if a is not NoneType)
    return annotation


def _field_annotation(field: FieldInfo | ComputedFieldInfo) -> type[ThrsValues]:
    raw = field.annotation if isinstance(field, FieldInfo) else field.return_type
    return _strip_none(raw)


def _describe_mapping(
    config: Config,
    mapping: MqttSendMapping[ThrsValues] | MqttReceiveMapping[ThrsValues],
) -> list[
    tuple[str, type[ThrsValues], ComponentType, str | None, dict[str, Any] | None]
]:
    """Each topic of a mapping, using its own topic-building logic."""
    if isinstance(mapping, PartialMqttMapping):
        if mapping._topic_prefix == config.mqtt_devices_topic_prefix:
            return []

        fields = (
            mapping._cls.model_computed_fields
            if mapping._only_computed_fields
            else mapping._cls.model_fields
        )
        return [
            (
                mapping._topic(name, field),
                _field_annotation(field),
                get_component_type(field),
                get_yard_tag(field),
                get_links(field),
            )
            for name, field in fields.items()
        ]
    if isinstance(mapping, DirectMqttMapping):
        return [(mapping._topic, mapping._cls, None, None, None)]
    if isinstance(mapping, ModuleMqttMapping):
        return [
            pair
            for sub in mapping._mappings.values()
            for pair in _describe_mapping(config, sub)
        ]
    if isinstance(mapping, MergedModuleMqttMapping):
        return []  # Only used for simulating amcs devices
    raise TypeError(
        f"Don't know how to describe {type(mapping)!r} for the AsyncAPI spec"
    )


async def _dummy_publish(_value) -> None:
    return None


class RecordingConnector(MqttConnector):
    """Fake MqttConnector that records what the *Channels constructors register."""

    # MqttConnector's own __init__ needs an MQTT client, which recording doesn't.
    def __init__(self, config: Config) -> None:  # pyrefly: ignore[missing-super-call]
        self.topics: list[TopicMapping] = []
        self._config = config

    @override
    def _register_listener(self, receiver: MqttReceiveMapping[Any]) -> None:
        for topic, payload, component_type, yard_tag, links in _describe_mapping(
            self._config, receiver
        ):
            self.topics.append(
                TopicMapping(
                    topic=topic,
                    payload_type=payload,
                    direction="receive",
                    component_type=component_type,
                    yard_tag=yard_tag,
                    links=links,
                )
            )

    @override
    def _create_publisher(
        self, sender: MqttSendMapping[Any], retain: bool = False
    ) -> Callable[[Any], Awaitable[None]]:
        for topic, payload, component_type, yard_tag, links in _describe_mapping(
            self._config, sender
        ):
            self.topics.append(
                TopicMapping(
                    topic=topic,
                    payload_type=payload,
                    direction="send",
                    component_type=component_type,
                    retain=retain,
                    yard_tag=yard_tag,
                    links=links,
                )
            )

        return _dummy_publish


def collect_topics(config: Config, thrs_mode: Mode) -> list[TopicMapping]:
    modules = thrs_mode.control_modules
    simulation_description = thrs_mode.simulation_description

    if simulation_description is None:
        raise RuntimeError(
            'Mode "thrs" has no simulation description; cannot build the spec.'
        )

    connector = RecordingConnector(config)

    for module_name, description in modules.items():
        ControlChannels(connector, config, module_name, description)

    SimulationChannels(
        connector,
        config,
        # The simulated devices are covered by other specs
        sensor_values_clss={},
        control_values_clss={},
        simulation_inputs_cls=type(simulation_description.simulation_inputs),
        simulation_outputs_cls=simulation_description.simulation_outputs_cls,
        initial_control_values=CombinedValues(values={}),
    )
    DirectivesChannels(connector, config)

    return connector.topics

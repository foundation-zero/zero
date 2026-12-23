import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Annotated
from unittest import mock

import pytest
import zero_aiomqtt
from aiomqtt import Client, MqttError, Topic
from pydantic import computed_field

from tests.orchestration.simples import (
    SimpleControllerState,
    SimpleInOut,
    SimpleMode,
    SimpleParameters,
)
from thrs.control.state import AutomationMode
from thrs.input_output.base import (
    CombinedValues,
    Stamped,
    ThrsValues,
    TopicOverride,
    component_meta,
    computed_meta,
)
from thrs.input_output.definitions.control import Pump, Valve
from thrs.input_output.definitions.sensor import (
    FlowSensor,
    TemperatureDelta,
    TemperatureSensor,
)
from thrs.input_output.definitions.wire_context import WireContext
from thrs.orchestration.comms import (
    PENDING_PUBLISHES_WARNING_THRESHOLD,
    PUBLISH_TIMEOUT_SECONDS,
    ControlChannels,
    DerivedDeviceMqttMapping,
    DirectMqttMapping,
    MergedModuleMqttMapping,
    ModuleMqttMapping,
    MqttConnector,
    MqttReceiveMapping,
    PartialMqttMapping,
    SimulationChannels,
    new_mqtt_client,
)
from thrs.orchestration.config import Config
from thrs.orchestration.module import ModuleDescription


class ValuesWithTopics(ThrsValues):
    go_with_the: FlowSensor
    go_with_the_topic: Annotated[
        FlowSensor, component_meta(topic_override=TopicOverride(path="flow-topic"))
    ]

    @computed_field(
        json_schema_extra=computed_meta(topic_override=TopicOverride(path="flow-delta"))
    )
    @property
    def flow_delta(self) -> TemperatureDelta:
        return TemperatureDelta.from_temperature_sensors(
            temperature_supply=self.go_with_the.temperature,
            temperature_return=self.go_with_the_topic.temperature,
        )


class ValuesWithOwnDevice(ThrsValues):
    flow: Annotated[
        FlowSensor,
        component_meta(
            topic_override=TopicOverride(
                prefix="device", path="flow", command_suffix="set"
            )
        ),
    ]


class ValuesWithOptional(ThrsValues):
    flow: FlowSensor
    mode: SimpleMode | None = None


class MergeSensorValues(ThrsValues):
    pump: FlowSensor | None
    temperature: TemperatureSensor


class MergeControlValues(ThrsValues):
    pump: Pump
    valve: Valve


def merged_sensor_values() -> CombinedValues:
    return CombinedValues(
        {
            "module": MergeSensorValues(
                pump=FlowSensor(
                    flow=Stamped.stamp(10.0), temperature=Stamped.stamp(20.0)
                ),
                temperature=TemperatureSensor(temperature=Stamped.stamp(30.0)),
            )
        }
    )


def merged_control_values() -> CombinedValues:
    return CombinedValues(
        {
            "module": MergeControlValues(
                pump=Pump(dutypoint=Stamped.stamp(0.4), on=Stamped.stamp(True)),
                valve=Valve(setpoint=Stamped.stamp(0.6)),
            )
        }
    )


def merged_mapping() -> MergedModuleMqttMapping:
    return MergedModuleMqttMapping(
        {"module": MergeSensorValues}, {"module": MergeControlValues}, "base"
    )


class TestPartialMqttMapping:
    def test_split_to_topics(self):
        mapping = PartialMqttMapping(ValuesWithTopics, "base", "module")
        flow_sensor = FlowSensor(
            flow=Stamped.stamp(10.0), temperature=Stamped.stamp(25.0)
        )
        flow_sensor2 = FlowSensor(
            flow=Stamped.stamp(11.0), temperature=Stamped.stamp(27.0)
        )
        model = ValuesWithTopics(
            go_with_the=flow_sensor, go_with_the_topic=flow_sensor2
        )

        topics = mapping.split_to_topics(model)

        assert "base/module/go-with-the" in topics
        assert "base/flow-topic" in topics
        topic = topics["base/module/go-with-the"]
        assert FlowSensor.model_validate_json(topic) == flow_sensor
        topic2 = topics["base/flow-topic"]
        assert FlowSensor.model_validate_json(topic2) == flow_sensor2

    def test_split_to_topics_computed(self):
        mapping = PartialMqttMapping(
            ValuesWithTopics, "base", "module", only_computed_fields=True
        )
        flow_sensor = FlowSensor(
            flow=Stamped.stamp(10.0), temperature=Stamped.stamp(25.0)
        )
        flow_sensor2 = FlowSensor(
            flow=Stamped.stamp(11.0), temperature=Stamped.stamp(27.0)
        )
        model = ValuesWithTopics(
            go_with_the=flow_sensor, go_with_the_topic=flow_sensor2
        )

        topics = mapping.split_to_topics(model)

        assert "base/flow-delta" in topics
        topic = topics["base/flow-delta"]
        assert json.loads(topic) == {"DeltaT": {"Value": 2.0, "TimeStamp": mock.ANY}}

    def test_split_none_clears_the_topic(self):
        mapping = PartialMqttMapping(ValuesWithOptional, "base", "module")
        model = ValuesWithOptional(
            flow=FlowSensor(flow=Stamped.stamp(10.0), temperature=Stamped.stamp(25.0))
        )

        topics = mapping.split_to_topics(model)

        assert topics["base/module/mode"] == ""
        assert topics["base/module/flow"] != ""

    def test_subscribe_topic(self):
        mapping_no_suffix = PartialMqttMapping(ValuesWithTopics, "base", "module")

        assert mapping_no_suffix.subscribe_topics() == {
            "base/module/+",
            "base/flow-topic",
        }

    def test_receive_topics(self):
        mapping = PartialMqttMapping(ValuesWithTopics, "base", "module")

        assert mapping.receive_topics() == {
            "base/module/go-with-the",
            "base/flow-topic",
        }

    def test_override_prefix_and_command_suffix(self):
        values = PartialMqttMapping(ValuesWithOwnDevice, "base", "module")
        commands = PartialMqttMapping(ValuesWithOwnDevice, "base", "module", "Command")

        assert values.receive_topics() == {"device/flow"}
        assert commands.receive_topics() == {"device/flow/set"}

    def test_builder(self):
        mapping = PartialMqttMapping(SimpleInOut, "base", "module")

        flow_sensor = FlowSensor(
            flow=Stamped.stamp(15.0), temperature=Stamped.stamp(30.0)
        )
        mapping.handle_message(
            "base/module/go-with-the", flow_sensor.model_dump_json(by_alias=True)
        )
        result = mapping.result()
        assert result
        assert result == SimpleInOut(
            go_with_the=flow_sensor,
            external_available=result.external_available,
        )


class TestDirectMqttMapping:
    def test_split_to_topics(self):
        mapping = DirectMqttMapping(SimpleInOut, "sensors/data")
        model = SimpleInOut(
            go_with_the=FlowSensor(
                flow=Stamped.stamp(25.0), temperature=Stamped.stamp(1.2)
            )
        )
        topics = mapping.split_to_topics(model)

        assert "sensors/data" in topics
        assert topics["sensors/data"] == model.model_dump_json(by_alias=True)

    def test_split_none_clears_the_topic(self):
        mapping = DirectMqttMapping(SimpleInOut, "sensors/data")

        assert mapping.split_to_topics(None) == {"sensors/data": ""}

    def test_subscribe_topic(self):
        mapping = DirectMqttMapping(SimpleInOut, "sensors/data")

        assert mapping.subscribe_topics() == {"sensors/data"}

    def test_receive_topics(self):
        mapping = DirectMqttMapping(SimpleInOut, "sensors/data")

        assert mapping.receive_topics() == {"sensors/data"}

    def test_builder(self):
        mapping = DirectMqttMapping(SimpleInOut, "sensors/data")
        model = SimpleInOut(
            go_with_the=FlowSensor(
                flow=Stamped.stamp(15.0), temperature=Stamped.stamp(30.0)
            )
        )
        mapping.handle_message("sensors/data", model.model_dump_json(by_alias=True))
        assert mapping.result() == model


def _simple_model(flow: float) -> SimpleInOut:
    return SimpleInOut(
        go_with_the=FlowSensor(
            flow=Stamped.stamp(flow), temperature=Stamped.stamp(20.0)
        )
    )


class TestDirectMqttMappingAutoclear:
    def test_default_stays_sticky(self):
        mapping = DirectMqttMapping(SimpleInOut, "sensors/data")
        model = _simple_model(1.0)
        mapping.handle_message("sensors/data", model.model_dump_json(by_alias=True))
        assert mapping.result() == model
        assert mapping.result() == model

    def test_result_consumes_once(self):
        mapping = DirectMqttMapping(SimpleInOut, "sensors/data", autoclear=True)
        model = _simple_model(1.0)
        mapping.handle_message("sensors/data", model.model_dump_json(by_alias=True))
        assert mapping.result() == model
        assert mapping.result() is None

    def test_new_message_rearms(self):
        mapping = DirectMqttMapping(SimpleInOut, "sensors/data", autoclear=True)
        first = _simple_model(1.0)
        mapping.handle_message("sensors/data", first.model_dump_json(by_alias=True))
        assert mapping.result() == first
        assert mapping.result() is None
        second = _simple_model(2.0)
        mapping.handle_message("sensors/data", second.model_dump_json(by_alias=True))
        assert mapping.result() == second
        assert mapping.result() is None

    def test_for_module_passes_autoclear(self):
        mapping = DirectMqttMapping.for_module(
            SimpleInOut, "prefix", "module", type_topic="values", autoclear=True
        )
        model = _simple_model(1.0)
        topic = next(iter(mapping.subscribe_topics()))
        mapping.handle_message(topic, model.model_dump_json(by_alias=True))
        assert mapping.result() == model
        assert mapping.result() is None

    def test_for_module_passes_context(self):
        """A /set mapping takes a client's values without timestamps."""
        mapping = DirectMqttMapping.for_module(
            SimpleInOut,
            "prefix",
            "module",
            type_topic="values",
            context=WireContext.SET,
        )
        topic = next(iter(mapping.subscribe_topics()))
        mapping.handle_message(
            topic,
            '{"GoWithThe": {"Flow": {"Value": 1.0}, "Temperature": {"Value": 20.0}}}',
        )
        result = mapping.result()
        assert result is not None
        assert result.go_with_the.flow.value == 1.0


class TestControlChannelsAutoclear:
    def test_command_channels_consume(self, settings: Config):
        listeners: list[MqttReceiveMapping[object]] = []
        connector = mock.Mock()
        connector._register_listener.side_effect = listeners.append

        def create_publisher(*_args: object, **_kwargs: object) -> mock.AsyncMock:
            return mock.AsyncMock()

        connector._create_publisher.side_effect = create_publisher
        description = ModuleDescription(
            SimpleInOut,
            SimpleInOut,
            SimpleParameters,
            lambda _parameters, _time, _starting_values: mock.Mock(),
            SimpleControllerState,
            lambda _time: mock.Mock(),
        )
        channels = ControlChannels(connector, settings, "testmodule", description)

        def listener_for(fragment: str):
            return next(
                listener
                for listener in listeners
                if any(fragment in topic for topic in listener.subscribe_topics())
            )

        mode_listener = listener_for("automation-mode")
        mode_topic = next(iter(mode_listener.subscribe_topics()))
        mode_listener.handle_message(
            mode_topic, AutomationMode(mode="automatic").model_dump_json()
        )
        assert channels.get_automation_modes() == AutomationMode(mode="automatic")
        assert channels.get_automation_modes() is None

        parameters_listener = listener_for("parameters")
        parameters_topic = next(iter(parameters_listener.subscribe_topics()))
        parameters_listener.handle_message(
            parameters_topic, SimpleParameters().model_dump_json()
        )
        assert channels.get_parameters() == SimpleParameters()
        assert channels.get_parameters() is None

        manual_listener = listener_for("manual-values")
        manual_topic = next(iter(manual_listener.subscribe_topics()))
        manual_values = _simple_model(3.0)
        manual_listener.handle_message(
            manual_topic, manual_values.model_dump_json(by_alias=True)
        )
        assert channels.get_manual_controls() == manual_values
        assert channels.get_manual_controls() is None


class TestSimulationChannels:
    def test_control_values_start_at_the_initial_values(self, settings: Config):
        initial = CombinedValues(values={"module1": SimpleInOut.initial()})

        channels = SimulationChannels(
            mock.Mock(),
            settings,
            {"module1": SimpleInOut},
            {"module1": SimpleInOut},
            SimpleParameters,
            SimpleParameters,
            initial_control_values=initial,
        )

        assert channels.get_control_values() == initial


class TestCombinedMqttMapping:
    def test_split_to_topics(self):
        clss = {"module1": SimpleInOut}
        mapping = ModuleMqttMapping(clss, PartialMqttMapping)
        flow_sensor = FlowSensor(
            flow=Stamped.stamp(25.0), temperature=Stamped.stamp(1.2)
        )
        combined_values = CombinedValues(
            values={"module1": SimpleInOut(go_with_the=flow_sensor)}
        )

        topics = mapping.split_to_topics(combined_values)

        assert "/500000-thrs/module1/go-with-the" in topics
        assert topics[
            "/500000-thrs/module1/go-with-the"
        ] == flow_sensor.model_dump_json(by_alias=True)

    def test_subscribe_topic(self):
        clss = {"module1": SimpleInOut}
        mapping_no_suffix = ModuleMqttMapping(clss, PartialMqttMapping)

        assert mapping_no_suffix.subscribe_topics() == {"/500000-thrs/module1/+"}

    def test_receive_topics(self):
        clss = {"module1": ValuesWithTopics, "module2": ValuesWithTopics}
        mapping = ModuleMqttMapping(clss, PartialMqttMapping)

        assert mapping.receive_topics() == {
            "/500000-thrs/module1/go-with-the",
            "/500000-thrs/module2/go-with-the",
            "/flow-topic",
        }

    def test_handle_message_reaches_only_modules_receiving_the_topic(self):
        clss = {"module1": ValuesWithTopics, "module2": ValuesWithTopics}
        mapping = ModuleMqttMapping(clss, PartialMqttMapping)
        payload = sensor_value(1, 2).model_dump_json(by_alias=True)

        mapping.handle_message("/500000-thrs/module1/go-with-the", payload)
        mapping.handle_message("/flow-topic", payload)
        assert mapping.result() is None

        mapping.handle_message("/500000-thrs/module2/go-with-the", payload)
        result = mapping.result()
        assert result
        assert result.values.keys() == {"module1", "module2"}

    def test_builder(self):
        clss = {"module1": SimpleInOut}
        mapping = ModuleMqttMapping(clss, PartialMqttMapping)

        flow_sensor = FlowSensor(
            flow=Stamped.stamp(50.0), temperature=Stamped.stamp(5.0)
        )
        mapping.handle_message(
            "/500000-thrs/module1/go-with-the",
            flow_sensor.model_dump_json(by_alias=True),
        )
        result = mapping.result()
        assert result
        assert result == CombinedValues(
            {
                "module1": SimpleInOut(
                    go_with_the=flow_sensor,
                    external_available=result.values["module1"].external_available,
                )
            }
        )

    def test_starts_from_the_initial_values(self):
        clss = {"module1": SimpleInOut, "module2": SimpleInOut}
        initial = CombinedValues(
            values={
                "module1": SimpleInOut.initial(),
                "module2": SimpleInOut.initial(),
            }
        )
        mapping = ModuleMqttMapping(clss, PartialMqttMapping, initial=initial)
        assert mapping.result() == initial

        flow_sensor = FlowSensor(
            flow=Stamped.stamp(50.0), temperature=Stamped.stamp(5.0)
        )
        mapping.handle_message(
            "/500000-thrs/module1/go-with-the",
            flow_sensor.model_dump_json(by_alias=True),
        )

        assert mapping.result() == CombinedValues(
            values={
                "module1": initial.values["module1"].model_copy(
                    update={"go_with_the": flow_sensor}
                ),
                "module2": initial.values["module2"],
            }
        )


@pytest.fixture
async def mqtt_client(settings: Config) -> AsyncIterator[Client]:
    async with Client(settings.mqtt_host, settings.mqtt_port) as client:
        yield client


@pytest.fixture
def mock_mqtt_client() -> mock.AsyncMock:
    mock_mqtt_client = mock.AsyncMock(Client)

    async def receive_messages(
        connector: MqttConnector, messages: dict[str, ThrsValues]
    ):
        async def return_messages():
            for topic, payload in messages.items():
                yield mock.Mock(topic=Topic(topic), payload=payload.model_dump_json())

        mock_mqtt_client.messages = return_messages()

    mock_mqtt_client.receive_messages = receive_messages

    return mock_mqtt_client


def sensor_value(flow: int, temperature: int):
    return FlowSensor(flow=Stamped.stamp(flow), temperature=Stamped.stamp(temperature))


def combined_values(sensor1: FlowSensor, sensor2: FlowSensor):
    return CombinedValues(
        values={
            "module": ValuesWithTopics(go_with_the=sensor1, go_with_the_topic=sensor2)
        }
    )


async def test_mqtt_connector_dispatches_only_received_topics(
    mock_mqtt_client: mock.AsyncMock,
):
    connector = MqttConnector(mock_mqtt_client)
    mapping = PartialMqttMapping(ValuesWithTopics, "base", "module")
    connector._register_listener(mapping)
    await mock_mqtt_client.receive_messages(
        connector,
        {
            "base/module/go-with-the": sensor_value(1, 2),
            "base/module/unknown-component": sensor_value(3, 4),
        },
    )

    with mock.patch.object(
        mapping, "handle_message", wraps=mapping.handle_message
    ) as handle_message:
        await (await connector.run())

    assert [call.args[0] for call in handle_message.call_args_list] == [
        "base/module/go-with-the"
    ]


async def test_mqtt_connector_raises_pending_publishes_warning_threshold():
    client = Client("localhost")

    MqttConnector(client)

    assert client.pending_calls_threshold == PENDING_PUBLISHES_WARNING_THRESHOLD


async def test_new_mqtt_client_raises_pending_publishes_warning_threshold():
    client = new_mqtt_client("localhost")

    assert client.pending_calls_threshold == PENDING_PUBLISHES_WARNING_THRESHOLD


async def test_mqtt_connector_publisher_uses_mapping(mock_mqtt_client: mock.AsyncMock):
    connector = MqttConnector(mock_mqtt_client)
    publisher = connector._create_publisher(
        ModuleMqttMapping(
            {"module": ValuesWithTopics},
            PartialMqttMapping,
            "devices_topic_prefix",
            "Command",
        )
    )

    first_values = combined_values(sensor_value(1, 2), sensor_value(3, 4))
    second_values = combined_values(sensor_value(4, 8), sensor_value(5, 9))
    third_values = combined_values(sensor_value(16, 32), sensor_value(17, 33))

    await publisher(first_values)
    await publisher(second_values)
    await publisher(third_values)

    published_topics = {
        call.args[0] for call in mock_mqtt_client.publish.call_args_list
    }
    assert published_topics == {
        "devices_topic_prefix/500000-thrs/module/go-with-the/Command",
        "devices_topic_prefix/flow-topic/Command",
    }

    assert mock_mqtt_client.publish.call_args_list == [
        mock.call(
            "devices_topic_prefix/500000-thrs/module/go-with-the/Command",
            mock.ANY,
            qos=0,
            retain=False,
            timeout=PUBLISH_TIMEOUT_SECONDS,
        ),
        mock.call(
            "devices_topic_prefix/flow-topic/Command",
            mock.ANY,
            qos=0,
            retain=False,
            timeout=PUBLISH_TIMEOUT_SECONDS,
        ),
        mock.call(
            "devices_topic_prefix/500000-thrs/module/go-with-the/Command",
            mock.ANY,
            qos=0,
            retain=False,
            timeout=PUBLISH_TIMEOUT_SECONDS,
        ),
        mock.call(
            "devices_topic_prefix/flow-topic/Command",
            mock.ANY,
            qos=0,
            retain=False,
            timeout=PUBLISH_TIMEOUT_SECONDS,
        ),
        mock.call(
            "devices_topic_prefix/500000-thrs/module/go-with-the/Command",
            mock.ANY,
            qos=0,
            retain=False,
            timeout=PUBLISH_TIMEOUT_SECONDS,
        ),
        mock.call(
            "devices_topic_prefix/flow-topic/Command",
            mock.ANY,
            qos=0,
            retain=False,
            timeout=PUBLISH_TIMEOUT_SECONDS,
        ),
    ]
    assert mock_mqtt_client.publish.await_count == 6
    assert all(
        "flow-delta" not in call.args[0]
        for call in mock_mqtt_client.publish.call_args_list
    )

    calls = mock_mqtt_client.publish.call_args_list
    assert len(calls) == 6
    for call in calls:
        assert call.kwargs["qos"] == 0
        assert call.kwargs["retain"] is False

    payloads = [FlowSensor.model_validate_json(call.args[1]) for call in calls]
    expected_values = [
        (1, 2),
        (3, 4),
        (4, 8),
        (5, 9),
        (16, 32),
        (17, 33),
    ]
    for payload, (flow, temperature) in zip(payloads, expected_values, strict=False):
        assert payload.flow.value == flow
        assert payload.temperature.value == temperature

    payload_json = [json.loads(call.args[1]) for call in calls]
    assert payload_json[0] == {
        "Flow": {"Value": 1, "TimeStamp": mock.ANY},
        "Temperature": {"Value": 2, "TimeStamp": mock.ANY},
        "Quantity": {
            "Value": 0.0,
            "TimeStamp": "1970-01-01T00:00:00Z",
        },
    }
    assert payload_json[1] == {
        "Flow": {"Value": 3, "TimeStamp": mock.ANY},
        "Temperature": {"Value": 4, "TimeStamp": mock.ANY},
        "Quantity": {"Value": 0.0, "TimeStamp": "1970-01-01T00:00:00Z"},
    }


class TestMergedModuleMqttMapping:
    def test_split_to_topics_merges_sensor_and_control_per_component(self):
        topics = merged_mapping().split_to_topics(
            (merged_sensor_values(), merged_control_values())
        )

        assert set(topics) == {
            "base/500000-thrs/module/pump",
            "base/500000-thrs/module/temperature",
            "base/500000-thrs/module/valve",
        }

        pump_payload = json.loads(topics["base/500000-thrs/module/pump"])
        # sensor keys merged with the actuated CC_ key on one topic
        assert pump_payload["CC_DutyPoint"]["Value"] == 0.4
        assert pump_payload["CC_OnOff"]["Value"] is True
        assert pump_payload["Flow"]["Value"] == 10.0
        assert pump_payload["Temperature"]["Value"] == 20.0
        assert "Quantity" in pump_payload

        # control-only components keep their actuated payload
        valve_payload = json.loads(topics["base/500000-thrs/module/valve"])
        assert valve_payload == {"CC_Setpoint": mock.ANY}
        # sensor-only components keep their plain payload
        temperature_payload = json.loads(topics["base/500000-thrs/module/temperature"])
        assert set(temperature_payload) == {"Temperature"}

    def test_split_to_topics_leaves_out_a_sensor_component_not_read_yet(self):
        sensor_values = CombinedValues(
            {
                "module": MergeSensorValues(
                    pump=None,
                    temperature=TemperatureSensor(temperature=Stamped.stamp(30.0)),
                )
            }
        )

        topics = merged_mapping().split_to_topics(
            (sensor_values, merged_control_values())
        )

        pump_payload = json.loads(topics["base/500000-thrs/module/pump"])
        assert set(pump_payload) == {"CC_DutyPoint", "CC_OnOff"}


class DerivedValues(ThrsValues):
    supply: TemperatureSensor

    @computed_field(
        json_schema_extra=computed_meta(
            topic_override=TopicOverride(path="250000-fresh-water/hot/hot-temperature")
        )
    )
    @property
    def hot_temperature(self) -> TemperatureSensor:
        return TemperatureSensor(temperature=self.supply.temperature)

    @computed_field
    @property
    def without_topic(self) -> TemperatureSensor:
        return TemperatureSensor(temperature=self.supply.temperature)


class TestDerivedDeviceMqttMapping:
    def test_publishes_only_the_derived_values_that_name_a_topic(self):
        mapping = DerivedDeviceMqttMapping(DerivedValues, "base")

        topics = mapping.split_to_topics(
            (
                DerivedValues(
                    supply=TemperatureSensor(temperature=Stamped.stamp(45.0))
                ),
                datetime.now(UTC),
            )
        )

        assert mapping.topics() == {"base/250000-fresh-water/hot/hot-temperature"}
        assert set(topics) == mapping.topics()
        payload = json.loads(topics["base/250000-fresh-water/hot/hot-temperature"])
        assert payload["Temperature"]["Value"] == 45.0

    def test_publishes_under_the_prefix_a_derived_value_overrides(self):
        mapping = DerivedDeviceMqttMapping(DerivedValuesWithPrefix, "base")

        assert mapping.topics() == {"other/heat-pump"}

    def test_two_derived_values_on_one_topic_are_refused(self):
        with pytest.raises(ValueError, match="hot-temperature"):
            DerivedDeviceMqttMapping(DerivedValuesSharingATopic, "base")

    def test_stamps_the_derived_values_with_the_given_time(self):
        set_at = datetime(2026, 1, 1, tzinfo=UTC)
        tick_at = datetime(2026, 1, 1, 2, tzinfo=UTC)
        supply = TemperatureSensor(temperature=Stamped(value=45.0, timestamp=set_at))

        topics = DerivedDeviceMqttMapping(DerivedValues, "base").split_to_topics(
            (DerivedValues(supply=supply), tick_at)
        )

        payload = json.loads(topics["base/250000-fresh-water/hot/hot-temperature"])
        assert datetime.fromisoformat(payload["Temperature"]["TimeStamp"]) == tick_at


class DerivedValuesWithPrefix(ThrsValues):
    supply: TemperatureSensor

    @computed_field(
        json_schema_extra=computed_meta(
            topic_override=TopicOverride(prefix="other", path="heat-pump")
        )
    )
    @property
    def heat_pump(self) -> TemperatureSensor:
        return TemperatureSensor(temperature=self.supply.temperature)


class DerivedValuesSharingATopic(DerivedValues):
    @computed_field(
        json_schema_extra=computed_meta(
            topic_override=TopicOverride(path="250000-fresh-water/hot/hot-temperature")
        )
    )
    @property
    def same_temperature(self) -> TemperatureSensor:
        return TemperatureSensor(temperature=self.supply.temperature)


class DeviceValues(ThrsValues):
    hot_temperature: Annotated[
        TemperatureSensor,
        component_meta(
            topic_override=TopicOverride(path="250000-fresh-water/hot/hot-temperature")
        ),
    ]


class TestSimulationChannelsDerivedDevices:
    def test_derived_input_and_output_on_one_topic_are_refused(self, settings: Config):
        with pytest.raises(ValueError, match="hot-temperature"):
            SimulationChannels(
                mock.Mock(),
                settings,
                {"module1": SimpleInOut},
                {"module1": SimpleInOut},
                DerivedValues,
                DerivedValues,
                initial_control_values=CombinedValues(
                    values={"module1": SimpleInOut.initial()}
                ),
            )

    def test_derived_value_on_a_topic_a_modules_device_has_is_refused(
        self, settings: Config
    ):
        with pytest.raises(ValueError, match="hot-temperature"):
            SimulationChannels(
                mock.Mock(),
                settings,
                {"module1": DeviceValues},
                {"module1": SimpleInOut},
                DerivedValues,
                SimpleParameters,
                initial_control_values=CombinedValues(
                    values={"module1": SimpleInOut.initial()}
                ),
            )


def reconnecting_client(error: str) -> mock.AsyncMock:
    client = mock.AsyncMock(zero_aiomqtt.Client)
    client.connected = True
    client.publish.side_effect = MqttError(error)
    return client


def command_publisher(connector: MqttConnector):
    return connector._create_publisher(
        PartialMqttMapping(ValuesWithTopics, "base", "module", "Command")
    )


def values(flow: int) -> ValuesWithTopics:
    return ValuesWithTopics(
        go_with_the=sensor_value(flow, 0), go_with_the_topic=sensor_value(flow, 0)
    )


def published_flows(client: mock.AsyncMock) -> list[float]:
    return [
        FlowSensor.model_validate_json(call.args[1]).flow.value
        for call in client.publish.call_args_list
    ]


async def test_mqtt_connector_drops_a_failed_publish_and_sends_the_next():
    client = reconnecting_client("Not connected to the MQTT broker")
    publish = command_publisher(MqttConnector(client))

    await publish(values(1))
    client.publish.side_effect = None
    await publish(values(2))

    # 1 failed and is not sent again; 2 goes out
    assert published_flows(client) == [1, 1, 2, 2]

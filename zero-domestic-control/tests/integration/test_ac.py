import asyncio
import json
from asyncio import TaskGroup, create_task
from collections.abc import AsyncIterator
from typing import Any

from aiomqtt import Client as MqttClient
from aiomqtt import Message
from pyModbusTCP.client import ModbusClient
from pytest import fixture

from domestic_control.config import Settings
from domestic_control.messages import RoomTemperatureSetpoint
from domestic_control.mqtt import ControlReceive, ControlSend, DataCollection
from domestic_control.services.ac import Ac, AcControl, AcInterface
from domestic_control.services.ac.thrs import Thrs
from domestic_control.services.stubs.ac import AcStub


@fixture
def settings() -> Settings:
    return Settings()


async def _mqtt_client(settings: Settings) -> AsyncIterator[MqttClient]:
    async with MqttClient(settings.mqtt_host, settings.mqtt_port) as client:
        yield client


@fixture
async def modbus_client(settings: Settings) -> ModbusClient:
    return ModbusClient(
        host=settings.air_conditioning_host,
        port=settings.air_conditioning_port,
        auto_open=True,
    )


mqtt_client = fixture(_mqtt_client)
mqtt_client2 = fixture(_mqtt_client)
mqtt_client3 = fixture(_mqtt_client)


async def test_control_receive(
    settings: Settings, mqtt_client: MqttClient, mqtt_client2: MqttClient
):
    """Test that the ControlSend messages reach ControlReceive"""
    control_send = ControlSend(mqtt_client)
    control_receive = ControlReceive(mqtt_client2)

    await control_receive.listen()

    await control_send.send_room_temperature_setpoint("owners-cabin", 10)
    await asyncio.sleep(1)
    async for message in control_receive.messages:
        assert message.id == "owners-cabin"
        assert isinstance(message, RoomTemperatureSetpoint)
        assert message.temperature == 10
        break


async def test_termodinamica_adjustment_forwarded_to_thrs(
    settings: Settings,
    modbus_client: ModbusClient,
    mqtt_client: MqttClient,
    mqtt_client2: MqttClient,
    mqtt_client3: MqttClient,
):
    """Test that the AC adjustments are forwarded to THRS and domestic/ac topics"""
    stub = AcStub(settings.air_conditioning_host, settings.air_conditioning_port)
    ac_interface = AcInterface(modbus_client)
    thrs = Thrs(mqtt_client)
    data_collection = DataCollection(mqtt_client)
    control_receiver = ControlReceive(mqtt_client2)
    ac_control = AcControl(control_receiver, ac_interface, thrs, data_collection)

    await mqtt_client3.subscribe("thrs/#", qos=1)
    await mqtt_client3.subscribe("domestic/ac", qos=1)
    received_messages = []

    async def _receive():
        async for message in mqtt_client3.messages:
            received_messages.append(message)

    stub_run = create_task(stub.run())
    receive = create_task(_receive())
    ac_run = create_task(await ac_control.run())

    try:
        await asyncio.sleep(0.1)
        ac_interface.write_room_temperature_setpoint("dutch-cabin", 15)
        await asyncio.sleep(0.2)
        assert next(
            True
            for m in received_messages
            if m.topic.value == "thrs/room-temperature-setpoint/dutch-cabin"
            and json.loads(m.payload).get("temperature") == 15.0
        )
        assert next(
            True
            for m in received_messages
            if m.topic.value == "domestic/ac"
            and _pick_json(m.payload, ["id", "temperature_setpoint"])
            == {"id": "dutch-cabin", "temperature_setpoint": 15.0}
        )
    finally:
        stub_run.cancel()
        ac_run.cancel()
        receive.cancel()


async def test_setting_setpoints(
    settings: Settings,
    modbus_client: ModbusClient,
    mqtt_client: MqttClient,
    mqtt_client2: MqttClient,
    mqtt_client3: MqttClient,
):
    """Test that the setpoint is set correctly in AC and sent to THRS and domestic/ac topics"""
    stub = AcStub(settings.air_conditioning_host, settings.air_conditioning_port)
    ac_interface = AcInterface(modbus_client)
    thrs = Thrs(mqtt_client)
    data_collection = DataCollection(mqtt_client)
    control_send = ControlSend(mqtt_client)
    control_receiver = ControlReceive(mqtt_client2)
    ac = Ac(control_send)
    ac_control = AcControl(control_receiver, ac_interface, thrs, data_collection)

    await mqtt_client3.subscribe("thrs/#", qos=1)
    await mqtt_client3.subscribe("domestic/ac", qos=1)
    received_messages: list[Message] = []

    async def _receive():
        async for message in mqtt_client3.messages:
            received_messages.append(message)

    receive = create_task(_receive())
    stub_run = create_task(stub.run())
    ac_run = create_task(await ac_control.run())

    try:
        await ac.write_room_temperature_setpoint("french-cabin", 20)
        await asyncio.sleep(0.2)
        assert ac_interface.read_room_temperature_setpoint("french-cabin") == 20
        assert next(
            True
            for m in received_messages
            if m.topic.value == "thrs/room-temperature-setpoint/french-cabin"
            and json.loads(m.payload).get("temperature") == 20.0
        )
        assert next(
            True
            for m in received_messages
            if m.topic.value == "domestic/ac"
            and _pick_json(m.payload, ["id", "temperature_setpoint"])
            == {"id": "french-cabin", "temperature_setpoint": 20.0}
        )
        received_messages = []
        await asyncio.sleep(0.1)
        await ac.write_room_humidity_setpoint("italian-cabin", 0.5)
        await asyncio.sleep(0.2)
        assert ac_interface.read_room_humidity_setpoint("italian-cabin") == 0.5
        assert next(
            True
            for m in received_messages
            if m.topic.value == "thrs/room-humidity-setpoint/italian-cabin"
            and json.loads(m.payload).get("humidity") == 0.5
        )
        assert next(
            True
            for m in received_messages
            if m.topic.value == "domestic/ac"
            and _pick_json(m.payload, ["id", "humidity_setpoint"])
            == {"id": "italian-cabin", "humidity_setpoint": 0.5}
        )
    finally:
        stub_run.cancel()
        ac_run.cancel()
        receive.cancel()


def _pick_json(message: bytes, fields: list[str]) -> dict[str, Any]:
    """Pick specific fields from a JSON message."""
    data = json.loads(message)
    picked_data = {key: value for key, value in data.items() if key in fields}
    return picked_data


async def test_multiple_mutations(
    settings: Settings,
    modbus_client: ModbusClient,
    mqtt_client: MqttClient,
    mqtt_client2: MqttClient,
    mqtt_client3: MqttClient,
):
    """When multiple mutations are made simultaneously to Termodinamica, test if they are forwarded correctly and not overwritten."""
    stub = AcStub(settings.air_conditioning_host, settings.air_conditioning_port)
    ac_interface = AcInterface(modbus_client)
    thrs = Thrs(mqtt_client)
    data_collection = DataCollection(mqtt_client)
    control_send = ControlSend(mqtt_client)
    control_receiver = ControlReceive(mqtt_client2)
    ac = Ac(control_send)
    ac_control = AcControl(control_receiver, ac_interface, thrs, data_collection)

    stub_run = create_task(stub.run())
    ac_run = create_task(await ac_control.run())

    try:
        await asyncio.sleep(0.1)
        async with TaskGroup() as tg:
            for room_id in ["dutch-cabin", "californian-lounge"]:
                tg.create_task(
                    ac.write_room_temperature_setpoint(room=room_id, temperature=19)
                )
        await asyncio.sleep(1)

        assert ac_interface.read_room_temperature_setpoint("dutch-cabin") == 19
        assert ac_interface.read_room_temperature_setpoint("californian-lounge") == 19
    finally:
        stub_run.cancel()
        ac_run.cancel()

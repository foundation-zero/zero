import asyncio

import pytest
from aiomqtt import MqttError
from pytest_mock import MockerFixture

from domestic_control.messages import Message
from domestic_control.mqtt import send_message, unwrap_mqtt_errors


class MessageWithIdInTopic(Message):
    TOPIC = "test/:id"
    id: str
    value: int


class MessageWithoutIdInTopic(Message):
    TOPIC = "test"
    id: str
    value: int


async def test_message_with_id_in_topic(mocker: MockerFixture):
    mqtt_mock = mocker.AsyncMock()
    await send_message(mqtt_mock, MessageWithIdInTopic(id="1", value=1))
    mqtt_mock.publish.assert_called_with("test/1", '{"value":1}', qos=1)


async def test_message_without_id_in_topic(mocker: MockerFixture):
    mqtt_mock = mocker.AsyncMock()
    await send_message(mqtt_mock, MessageWithoutIdInTopic(id="1", value=1))
    mqtt_mock.publish.assert_called_with("test", '{"id":"1","value":1}', qos=1)


async def test_unwrap_mqtt_errors_raises_the_first_nested_mqtt_error():
    error = MqttError("lost")

    async def fail() -> None:
        raise error

    async def fail_in_group() -> None:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(fail())

    with pytest.raises(MqttError) as raised:
        async with unwrap_mqtt_errors(), asyncio.TaskGroup() as tg:
            tg.create_task(fail_in_group())

    assert raised.value is error

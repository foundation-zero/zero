import logging

import pytest
from aiomqtt import MqttError
from pytest_mock import MockerFixture

from domestic_control.messages import Message
from domestic_control.mqtt import PUBLISH_TIMEOUT, DataCollection, send_message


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
    mqtt_mock.publish.assert_called_with(
        "test/1", '{"value":1}', qos=1, timeout=PUBLISH_TIMEOUT
    )


async def test_message_without_id_in_topic(mocker: MockerFixture):
    mqtt_mock = mocker.AsyncMock()
    await send_message(mqtt_mock, MessageWithoutIdInTopic(id="1", value=1))
    mqtt_mock.publish.assert_called_with(
        "test", '{"id":"1","value":1}', qos=1, timeout=PUBLISH_TIMEOUT
    )


async def test_data_collection_drops_messages_with_one_warning_per_outage(
    mocker: MockerFixture, caplog: pytest.LogCaptureFixture
):
    mqtt_mock = mocker.AsyncMock()
    data = DataCollection(mqtt_mock)
    message = MessageWithoutIdInTopic(id="1", value=1)

    with caplog.at_level(logging.WARNING):
        mqtt_mock.publish.side_effect = MqttError("Not connected")
        await data.send(message)
        await data.send(message)
        mqtt_mock.publish.side_effect = None
        await data.send(message)
        mqtt_mock.publish.side_effect = MqttError("Not connected")
        await data.send(message)

    assert mqtt_mock.publish.await_count == 4
    assert len(caplog.records) == 2

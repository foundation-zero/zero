from unittest.mock import AsyncMock

import pytest
import zero_aiomqtt
from aiomqtt import MqttError
from pytest_mock import MockerFixture
from structlog.testing import capture_logs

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


def reconnecting_client(mocker: MockerFixture, connected: bool) -> AsyncMock:
    client = mocker.AsyncMock(zero_aiomqtt.Client)
    client.connected = connected
    client.publish.side_effect = MqttError("Not connected to the MQTT broker")
    return client


async def test_reconnecting_client_drops_a_failed_message_with_a_warning(
    mocker: MockerFixture,
):
    mqtt = reconnecting_client(mocker, connected=True)

    with capture_logs() as logs:
        await DataCollection(mqtt).send(MessageWithoutIdInTopic(id="1", value=1))

    assert logs == [
        {
            "event": "Dropping MQTT message",
            "log_level": "warning",
            "topic": "test",
            "error": str(mqtt.publish.side_effect),
        }
    ]


async def test_reconnecting_client_drops_quietly_while_disconnected(
    mocker: MockerFixture,
):
    mqtt = reconnecting_client(mocker, connected=False)

    with capture_logs() as logs:
        await DataCollection(mqtt).send(MessageWithoutIdInTopic(id="1", value=1))

    # zero_aiomqtt.Client logs the outage itself
    assert [entry["log_level"] for entry in logs] == ["debug"]


async def test_per_request_client_raises_for_the_api(mocker: MockerFixture):
    mqtt = mocker.AsyncMock()
    mqtt.publish.side_effect = MqttError("Operation timed out")

    with pytest.raises(MqttError):
        await send_message(mqtt, MessageWithoutIdInTopic(id="1", value=1))

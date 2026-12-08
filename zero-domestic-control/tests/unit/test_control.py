import asyncio
import logging
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import cast
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiomqtt import MqttError
from pytest_mock import MockerFixture

from domestic_control import control as control_module
from domestic_control.config import Settings
from domestic_control.control import Control, SessionDataCollection
from domestic_control.messages import Amplifier


@pytest.fixture
def control(mocker: MockerFixture) -> Control:
    mocker.patch.object(control_module, "HassControl")
    return Control(
        settings=MagicMock(spec=Settings, mqtt_host="broker", mqtt_port=1883),
        hass=MagicMock(),
        postgres=MagicMock(),
        ac_modbus_client=MagicMock(),
        ventilation_modbus_client=MagicMock(),
    )


@pytest.fixture
def clients(mocker: MockerFixture) -> list[AsyncMock]:
    """The clients the sessions open, in order."""
    opened: list[AsyncMock] = []

    @asynccontextmanager
    async def new_client(
        *_args: object, **_kwargs: object
    ) -> AsyncGenerator[AsyncMock]:
        client = AsyncMock()
        opened.append(client)
        yield client

    mocker.patch.object(control_module, "new_client", new_client)
    return opened


def _patch_controls(mocker: MockerFixture, run: Callable[[], Awaitable[None]]) -> None:
    for name in ("AvControl", "AcControl", "VentilationControl"):
        service = mocker.patch.object(control_module, name).return_value
        # run() returns the coroutine to start; side_effect=run would await it.
        service.run = AsyncMock(side_effect=lambda: run())  # noqa: PLW0108


async def test_session_raises_the_mqtt_error_of_a_failed_control(
    control: Control, clients: list[AsyncMock], mocker: MockerFixture
):
    connected_while_running: list[bool] = []

    async def run() -> None:
        connected_while_running.append(control.reconnector.connected)
        await asyncio.sleep(0)
        raise MqttError("Disconnected during message iteration")

    _patch_controls(mocker, run)

    # A bare MqttError, not an exception group, so the reconnector retries.
    with pytest.raises(MqttError):
        await control.session()

    assert connected_while_running == [True, True, True]
    assert len(clients) == 4


async def test_each_session_opens_new_clients(
    control: Control, clients: list[AsyncMock], mocker: MockerFixture
):
    async def run() -> None:
        raise MqttError("lost")

    _patch_controls(mocker, run)

    for _ in range(2):
        with pytest.raises(MqttError):
            await control.session()

    assert len({id(client) for client in clients}) == 8


async def test_session_data_collection_drops_messages_between_sessions():
    data = SessionDataCollection()
    await data.send(Amplifier(id="office", on=True))

    client = AsyncMock()
    data.client = client
    await data.send(Amplifier(id="office", on=True))

    client.publish.assert_awaited_once()


async def test_session_data_collection_warns_once_per_outage(
    caplog: pytest.LogCaptureFixture,
):
    data = SessionDataCollection()

    async def outage() -> list[int]:
        caplog.clear()
        for _ in range(3):
            await data.send(Amplifier(id="office", on=True))
        return [record.levelno for record in caplog.records]

    assert await outage() == [logging.WARNING, logging.DEBUG, logging.DEBUG]
    data.client = AsyncMock()
    data.client = None
    assert await outage() == [logging.WARNING, logging.DEBUG, logging.DEBUG]


async def test_session_ends_when_a_data_publish_fails(
    control: Control, clients: list[AsyncMock], mocker: MockerFixture
):
    started = asyncio.Event()

    async def run() -> None:
        started.set()
        await asyncio.Event().wait()

    _patch_controls(mocker, run)
    # The fixture patched HassControl; the sink it got is what Home Assistant sends to.
    _, sink = cast("MagicMock", control_module.HassControl).call_args.args
    session = asyncio.create_task(control.session())
    await started.wait()

    data_client = clients[3]
    data_client.publish.side_effect = MqttError("Disconnected")
    # Home Assistant sends from its own tasks, outside the session.
    await asyncio.create_task(sink.send(Amplifier(id="office", on=True)))

    with pytest.raises(MqttError):
        await session


async def test_session_data_collection_drops_messages_after_a_failed_publish():
    data = SessionDataCollection()
    client = AsyncMock()
    client.publish.side_effect = MqttError("Disconnected")
    data.client = client
    failure = asyncio.create_task(data.failure())
    await asyncio.sleep(0)

    await data.send(Amplifier(id="office", on=True))
    await data.send(Amplifier(id="office", on=True))

    client.publish.assert_awaited_once()
    with pytest.raises(MqttError):
        await failure

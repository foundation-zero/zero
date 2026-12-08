import asyncio
import logging
from asyncio import TaskGroup
from collections.abc import AsyncGenerator, Coroutine
from contextlib import asynccontextmanager

from aiomqtt import Client as MqttClient
from aiomqtt import MqttError
from homeassistant_api import WebsocketClient as HassClient
from pyModbusTCP.client import ModbusClient
from sqlalchemy.ext.asyncio import create_async_engine
from zero_aiomqtt import Reconnector, new_client

from domestic_control.config import Settings
from domestic_control.health import serve_health
from domestic_control.mqtt import ControlReceive, send_message, unwrap_mqtt_errors
from domestic_control.services.ac import AcControl, AcInterface
from domestic_control.services.ac.thrs import Thrs
from domestic_control.services.av import AvControl, Gude
from domestic_control.services.hass import HassControl
from domestic_control.services.ventilation.control import VentilationControl
from domestic_control.services.ventilation.interface import VentilationInterface
from domestic_control.sink import BeginSink, CompositeSink, PostgresSink, SinkMessage

logger = logging.getLogger(__name__)


class SessionDataCollection:
    """Publishes data messages over the data client of the current MQTT session.

    Between sessions there is no client and messages are not published, so
    nothing queued during an outage is sent afterwards. A failed publish ends
    the session through ``failure``, since callers send outside the session.
    """

    def __init__(self) -> None:
        self._client: MqttClient | None = None
        self._failure: asyncio.Future[None] | None = None
        self._dropped = False

    @property
    def client(self) -> MqttClient | None:
        return self._client

    @client.setter
    def client(self, client: MqttClient | None) -> None:
        self._client = client
        self._failure = (
            None if client is None else asyncio.get_running_loop().create_future()
        )
        self._dropped = False

    async def failure(self) -> None:
        """Wait for a publish of the current session to fail, and raise its error."""
        if self._failure is not None:
            await self._failure

    async def send(self, message: SinkMessage) -> None:
        if self._client is None:
            # Warn once per outage: Home Assistant keeps sending events.
            log = logger.debug if self._dropped else logger.warning
            log(f"MQTT is down, not publishing {type(message).__name__}")
            self._dropped = True
            return
        failure = self._failure
        try:
            await send_message(self._client, message)
        except MqttError as error:
            if failure is None or failure is not self._failure:
                return  # the session already ended
            self.client = None
            failure.set_exception(error)


class Control:
    """Main control class for the domestic control system delegating to various subcontrols.

    Home Assistant, Postgres and Modbus live as long as the process; the MQTT
    clients and the controls that use them are made anew for every MQTT session.
    """

    def __init__(
        self,
        settings: Settings,
        hass: HassClient,
        postgres: BeginSink,
        ac_modbus_client: ModbusClient,
        ventilation_modbus_client: ModbusClient,
    ) -> None:
        self._settings = settings
        self._data = SessionDataCollection()
        self._sink = CompositeSink(begin_sinks=[postgres], sinks=[self._data])
        self._hass_control = HassControl(hass, self._sink)
        self._ac_interface = AcInterface(ac_modbus_client)
        self._ventilation_interface = VentilationInterface(ventilation_modbus_client)
        self.reconnector = Reconnector()

    async def run(self) -> None:
        async with TaskGroup() as tg:
            tg.create_task(serve_health(lambda: self.reconnector.connected))
            tg.create_task(self._hass_control.run())
            tg.create_task(self.reconnector.run(self.session))

    def _mqtt_client(self, identifier: str) -> MqttClient:
        return new_client(
            self._settings.mqtt_host,
            port=self._settings.mqtt_port,
            identifier=identifier,
        )

    async def session(self) -> None:
        """Connect to MQTT and run the controls until a client fails."""
        async with (
            self._mqtt_client("domestic_ac") as ac_client,
            self._mqtt_client("domestic_ventilation") as ventilation_client,
            self._mqtt_client("domestic_av") as av_client,
            self._mqtt_client("data") as data_client,
        ):
            av_control = AvControl(Gude(av_client), self._sink)
            ac_control = AcControl(
                ControlReceive(ac_client),
                self._ac_interface,
                Thrs(ac_client),
                self._sink,
            )
            ventilation_control = VentilationControl(
                ControlReceive(ventilation_client),
                self._ventilation_interface,
                self._sink,
            )
            runs: list[Coroutine[None, None, None]] = []
            try:
                for control in (av_control, ac_control, ventilation_control):
                    runs.append(await control.run())  # noqa: PERF401 - keeps the runs so far to close
            except BaseException:
                for run in runs:
                    run.close()
                raise
            self._data.client = data_client
            self.reconnector.mark_connected()
            try:
                async with unwrap_mqtt_errors(), TaskGroup() as tg:
                    tg.create_task(self._data.failure())
                    for run in runs:
                        tg.create_task(run)
            finally:
                self._data.client = None

    @asynccontextmanager
    @staticmethod
    async def init_from_settings(settings: Settings) -> AsyncGenerator[Control]:
        with HassClient(
            settings.home_assistant_ws_url, settings.home_assistant_token
        ) as hass:
            yield Control(
                settings=settings,
                hass=hass,
                postgres=PostgresSink(create_async_engine(settings.pg_url)),
                ac_modbus_client=ModbusClient(
                    host=settings.air_conditioning_host,
                    port=settings.air_conditioning_port,
                    auto_open=True,
                ),
                ventilation_modbus_client=ModbusClient(
                    host=settings.ventilation_host,
                    port=settings.ventilation_port,
                    auto_open=True,
                ),
            )

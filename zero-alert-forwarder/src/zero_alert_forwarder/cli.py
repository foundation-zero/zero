import asyncio
import json
import logging
from datetime import timedelta
from pathlib import Path
from secrets import token_hex
from typing import Annotated

import httpx
import structlog
from faststream.mqtt import MQTTBroker, ReconnectConfig
from faststream.security import SASLPlaintext
from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import (
    BaseSettings,
    CliApp,
    CliPositionalArg,
    CliSubCommand,
    SettingsConfigDict,
)

from zero_alert_forwarder.alarm_list import AlarmList
from zero_alert_forwarder.alert import AlertPriority, AlertUpdate
from zero_alert_forwarder.asyncapi import build_asyncapi
from zero_alert_forwarder.forwarder import Forwarder
from zero_alert_forwarder.liveness import Liveness
from zero_alert_forwarder.mqtt import (
    ALARM_LIST_TOPIC,
    AlarmListPublisher,
    alarm_list_publisher,
)
from zero_alert_forwarder.mysql import MysqlDayTables
from zero_alert_forwarder.ntfy import LogNotifier, Notifier, NtfyNotifier
from zero_alert_forwarder.readiness import Readiness
from zero_alert_forwarder.source import PollingAlertSource

logger = structlog.stdlib.get_logger(__name__)


SETTINGS_CONFIG = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8",
    extra="allow",
    env_nested_delimiter="__",
    cli_implicit_flags=True,
    cli_ignore_unknown_args=True,
)


class RunCmd(BaseSettings):
    model_config = SETTINGS_CONFIG

    mysql_hosts: Annotated[list[str], Field(min_length=1)]
    mysql_port: int = 3306
    mysql_user: str
    mysql_password: SecretStr
    mysql_database: str = "alerts"

    ntfy_url: str = "https://ntfy.sh"
    ntfy_topic: str
    ntfy_token: SecretStr | None = None

    poll_interval_seconds: Annotated[float, Field(ge=1, le=60)] = 10
    min_priority: AlertPriority = AlertPriority.WARNING
    updates: set[AlertUpdate] = {AlertUpdate.ACTIVATED}
    attempts: Annotated[int, Field(ge=1)] = 3
    dry_run: bool = False
    poll_timeout_seconds: Annotated[float, Field(gt=0)] = 10
    history_timeout_seconds: Annotated[float, Field(gt=0)] = 60
    liveness_path: Path | None = None
    readiness_path: Path | None = None

    mqtt_host: str | None = None
    mqtt_port: int = 1883
    mqtt_username: str | None = None
    mqtt_password: SecretStr | None = None
    alarm_list_min_priority: AlertPriority = AlertPriority.WARNING
    alarm_list_window_minutes: Annotated[float, Field(gt=0)] = 60
    alarm_list_interval_seconds: Annotated[float, Field(ge=1, le=60)] = 5

    async def cli_cmd(self) -> None:
        interval = timedelta(seconds=self.poll_interval_seconds)
        logger.info(
            "Starting alert forwarder",
            hosts=self.mysql_hosts,
            port=self.mysql_port,
            database=self.mysql_database,
            interval_s=interval.total_seconds(),
            min_priority=self.min_priority,
            updates=sorted(self.updates),
            ntfy_url=self.ntfy_url,
            dry_run=self.dry_run,
        )
        tables = [
            MysqlDayTables(
                host,
                self.mysql_port,
                self.mysql_user,
                self.mysql_password,
                self.mysql_database,
            )
            for host in self.mysql_hosts
        ]
        window = timedelta(minutes=self.alarm_list_window_minutes)
        alarms = (
            AlarmList(self.alarm_list_min_priority, window) if self.mqtt_host else None
        )
        async with (
            httpx.AsyncClient(base_url=self.ntfy_url, timeout=10) as client,
            asyncio.TaskGroup() as tasks,
        ):
            notifier: Notifier = (
                LogNotifier()
                if self.dry_run
                else NtfyNotifier(client, self.ntfy_topic, self.ntfy_token)
            )
            forwarder = Forwarder(
                PollingAlertSource(
                    tables,
                    interval,
                    liveness=Liveness(self.liveness_path),
                    readiness=Readiness(self.readiness_path),
                    poll_timeout=timedelta(seconds=self.poll_timeout_seconds),
                    history=alarms,
                    history_window=window,
                    history_timeout=timedelta(seconds=self.history_timeout_seconds),
                ),
                notifier,
                self.min_priority,
                self.updates,
                self.attempts,
                interval,
                alarms,
            )
            tasks.create_task(forwarder.run())
            if alarms:
                tasks.create_task(self._publisher(alarms).run())

    def _publisher(self, alarms: AlarmList) -> AlarmListPublisher:
        logger.info(
            "Alarm list target",
            min_priority=self.alarm_list_min_priority,
            broker=f"{self.mqtt_host}:{self.mqtt_port}",
            topic=ALARM_LIST_TOPIC,
        )
        broker = MQTTBroker(
            f"{self.mqtt_host}:{self.mqtt_port}",
            client_id=f"alert-forwarder-{token_hex(4)}",
            # Not under `faststream`, whose own handler would keep it out of the JSON.
            logger=logging.getLogger(f"{__name__}.faststream"),
            reconnect=ReconnectConfig(max_attempts=None, max_delay=30.0),
            keepalive=15,
            security=SASLPlaintext(
                self.mqtt_username, self.mqtt_password.get_secret_value()
            )
            if self.mqtt_username and self.mqtt_password
            else None,
        )
        return AlarmListPublisher(
            alarms,
            lambda: broker,
            alarm_list_publisher(broker),
            timedelta(seconds=self.alarm_list_interval_seconds),
        )


class GenerateAsyncApiCmd(BaseModel):
    """Writes the AsyncAPI spec of the alarm list, for zero-mqtt-graphql."""

    output_file: Annotated[
        CliPositionalArg[Path],
        Field(description="File to store the resulting asyncapi"),
    ]

    def cli_cmd(self) -> None:
        # FastStream keeps its publishers in a WeakSet; sorted, the committed spec is stable.
        spec = json.dumps(build_asyncapi(), indent=2, sort_keys=True)
        self.output_file.write_text(f"{spec}\n")


class ZeroAlertForwarder(BaseSettings, cli_kebab_case=True):
    model_config = SETTINGS_CONFIG

    run: CliSubCommand[RunCmd]
    generate_asyncapi: CliSubCommand[GenerateAsyncApiCmd]

    def cli_cmd(self) -> None:
        CliApp.run_subcommand(self)

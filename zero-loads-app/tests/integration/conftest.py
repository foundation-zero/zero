from collections.abc import AsyncIterator
from typing import Any, cast
from uuid import uuid4

import pytest
from aiomqtt import Client as MqttClient
from asgi_lifespan import LifespanManager
from factory.base import DictFactory
from factory.declarations import LazyFunction, Sequence
from httpx import ASGITransport, AsyncClient
from psycopg import Connection, connect
from pytest_postgresql import factories
from pytest_postgresql.executors import NoopExecutor
from sqlalchemy import bindparam, select, text
from sqlalchemy.dialects.postgresql import ARRAY, TEXT

import loads.api.dependencies as api_dependencies
from loads.api.api import app
from loads.api.db import SessionManager
from loads.api.schema import (
    AwsRanges,
    LoadCaseMappings,
    LoadCases,
    ReferenceValues,
    SailSetsCombined,
    Thresholds,
)
from loads.config import Settings
from loads.registry import at_sensors, fiber_optic_sensors, sail_system_sensors

_INTEGRATION_SETTINGS = Settings()


def clear_mutating_tables(
    *,
    host: str,
    port: int,
    user: str,
    dbname: str,
    password: str | None,
    autocommit: bool,
):
    with (
        connect(
            host=host,
            port=port,
            user=user,
            dbname=dbname,
            password=password,
            autocommit=autocommit,
        ) as conn,
        conn.cursor() as cursor,
    ):
        cursor.execute("DELETE FROM loads.thresholds")
        cursor.execute("DELETE FROM loads.reference_values")
        cursor.execute("DELETE FROM loads.load_case_mappings")
        cursor.execute("DELETE FROM loads.load_cases")


class ExistingDatabaseRef:
    def __init__(
        self,
        host: str,
        port: str,
        user: str,
        password: str,
        dbname: str,
        maintenance_dbname: str,
    ):
        self.host = host
        self.port = int(port)
        self.user = user
        self.password = password
        self.options = ""
        self.maintenance_dbname = maintenance_dbname
        self._template_dbname = dbname

    @property
    def template_dbname(self) -> str:
        return self._template_dbname


integration_admin_noproc = factories.postgresql_noproc(
    host=_INTEGRATION_SETTINGS.pg_host,
    port=_INTEGRATION_SETTINGS.pg_port,
    user=_INTEGRATION_SETTINGS.pg_user,
    password=_INTEGRATION_SETTINGS.pg_password,
    dbname="pytest_admin",
)
integration_test_source_noproc = factories.postgresql_noproc(
    depends_on="zero_db",
    dbname="zero_it_source",
    load=[clear_mutating_tables],
)
integration_postgresql = factories.postgresql(
    "integration_test_source_noproc", dbname="zero_it_client"
)


@pytest.fixture(scope="session")
def zero_db(integration_admin_noproc: NoopExecutor) -> ExistingDatabaseRef:
    return ExistingDatabaseRef(
        host=integration_admin_noproc.host,
        port=str(integration_admin_noproc.port),
        user=integration_admin_noproc.user,
        password=integration_admin_noproc.password or "",
        dbname=_INTEGRATION_SETTINGS.pg_db,
        maintenance_dbname=integration_admin_noproc.maintenance_dbname,
    )


@pytest.fixture
def integration_db_name(integration_postgresql: Connection) -> str:
    return integration_postgresql.info.dbname


@pytest.fixture(autouse=True)
def configure_integration_db(integration_db_name: str):
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setenv("PG_DB", integration_db_name)

    # Rehydrate runtime settings/session manager so app lifespan uses the cloned DB.
    api_dependencies.settings = Settings()
    api_dependencies.sessionmanager = SessionManager()

    yield
    monkeypatch.undo()


async def _mqtt_client(settings: Settings) -> AsyncIterator[MqttClient]:
    async with MqttClient(settings.mqtt_host, settings.mqtt_port) as client:
        yield client


mqtt_client_receive = pytest.fixture(_mqtt_client)
mqtt_client_send = pytest.fixture(_mqtt_client)
mqtt_client_external = pytest.fixture(_mqtt_client)


@pytest.fixture
async def sessionmanager(settings: Settings) -> AsyncIterator[SessionManager]:
    manager = SessionManager()
    manager.initialize(settings.pg_url)
    yield manager
    await manager.close()


@pytest.fixture(autouse=True)
async def reset_mutable_tables(sessionmanager: SessionManager):
    async with sessionmanager.connect() as connection:
        await connection.execute(text("DELETE FROM loads.thresholds"))
        await connection.execute(text("DELETE FROM loads.reference_values"))
        await connection.execute(text("DELETE FROM loads.load_case_mappings"))
        await connection.execute(text("DELETE FROM loads.load_cases"))


def _case_name(n: int) -> str:
    return f"it-case-{n}"


class LoadCaseFactory(DictFactory):
    id = LazyFunction(lambda: str(uuid4()))
    name = Sequence(_case_name)
    awa = 20.0
    aws = 22.0
    sail_set_id = 1


class LoadCaseMappingFactory(DictFactory):
    load_case_id = LazyFunction(lambda: str(uuid4()))
    awa_range_id = "upwind"
    aws_range_id = 1
    sail_set_id = 1


class ReferenceValueFactory(DictFactory):
    load_case_id = LazyFunction(lambda: str(uuid4()))
    variable_id = "main-sheet-load"
    tack = "port"
    alarm_low: float | None = None
    warning_low: float | None = None
    target = 9.6
    warning_high = 13.5
    alarm_high = 15.0


class ScenarioFactory:
    def __init__(self, manager: SessionManager):
        self._manager = manager

    async def _get_sail_set_id(self, sails: list[str]) -> int:
        sails_param = bindparam("sails", sorted(sails), type_=ARRAY(TEXT))
        async with self._manager.session() as session:
            result = await session.execute(
                select(SailSetsCombined.id).where(SailSetsCombined.sails == sails_param)
            )
            sail_set_id = cast(int | None, result.scalar_one_or_none())
            if sail_set_id is None:
                raise ValueError(f"No sail_set found for sails={sorted(sails)}")
            return sail_set_id

    async def _get_aws_range_id(self, aws_range: str) -> int:
        async with self._manager.session() as session:
            result = await session.execute(
                select(AwsRanges.id).where(
                    AwsRanges.aws_range == text(f"'{aws_range}'::numrange")
                )
            )
            aws_range_id = cast(int | None, result.scalar_one_or_none())
            if aws_range_id is None:
                raise ValueError(f"No aws_range found for range={aws_range}")
            return aws_range_id

    async def create_load_case(
        self,
        *,
        name: str,
        awa: float,
        aws: float,
        sails: list[str],
    ) -> str:
        sail_set_id = await self._get_sail_set_id(sails)
        payload = cast(
            dict[str, Any],
            LoadCaseFactory.build(name=name, awa=awa, aws=aws, sail_set_id=sail_set_id),
        )

        async with self._manager.session() as session:
            session.add(LoadCases(**payload))

        return payload["id"]

    async def map_load_case(
        self,
        *,
        load_case_id: str,
        awa_range_id: str,
        aws_range: str,
        sails: list[str],
    ) -> None:
        aws_range_id = await self._get_aws_range_id(aws_range)
        sail_set_id = await self._get_sail_set_id(sails)
        payload = cast(
            dict[str, Any],
            LoadCaseMappingFactory.build(
                load_case_id=load_case_id,
                awa_range_id=awa_range_id,
                aws_range_id=aws_range_id,
                sail_set_id=sail_set_id,
            ),
        )

        async with self._manager.session() as session:
            session.add(LoadCaseMappings(**payload))

    async def create_reference_value(
        self,
        *,
        load_case_id: str,
        variable_id: str,
        tack: str,
        alarm_low: float | None = None,
        warning_low: float | None = None,
        target: float | None = None,
        warning_high: float | None = None,
        alarm_high: float | None = None,
    ) -> None:
        payload = cast(
            dict[str, Any],
            ReferenceValueFactory.build(
                load_case_id=load_case_id,
                variable_id=variable_id,
                tack=tack,
                alarm_low=alarm_low,
                warning_low=warning_low,
                target=target,
                warning_high=warning_high,
                alarm_high=alarm_high,
            ),
        )
        async with self._manager.session() as session:
            session.add(ReferenceValues(**payload))

    async def create_threshold(
        self,
        *,
        variable_id: str,
        alarm_low: float | None = None,
        warning_low: float | None = None,
        warning_high: float | None = None,
        alarm_high: float | None = None,
    ) -> None:
        async with self._manager.session() as session:
            session.add(
                Thresholds(
                    variable_id=variable_id,
                    alarm_low=alarm_low,
                    warning_low=warning_low,
                    warning_high=warning_high,
                    alarm_high=alarm_high,
                )
            )

    async def create_case_with_mapping(
        self,
        *,
        name: str,
        awa: float,
        aws: float,
        sails: list[str],
        awa_range_id: str,
        aws_range: str,
    ) -> str:
        load_case_id = await self.create_load_case(
            name=name, awa=awa, aws=aws, sails=sails
        )
        await self.map_load_case(
            load_case_id=load_case_id,
            awa_range_id=awa_range_id,
            aws_range=aws_range,
            sails=sails,
        )
        return load_case_id

    async def seed_graphql_reference_defaults(self) -> None:
        default_sails = ["full-main", "full-mizzen", "blade"]
        load_case_id = await self.create_case_with_mapping(
            name="graphql-default-upwind-20-25",
            awa=25,
            aws=22,
            sails=default_sails,
            awa_range_id="upwind",
            aws_range="[20,25)",
        )
        for tack in ("port", "starboard"):
            await self.create_reference_value(
                load_case_id=load_case_id,
                variable_id="main-sheet-load",
                tack=tack,
                target=9.6,
                warning_high=13.5,
                alarm_high=15.0,
            )
        await self.create_reference_value(
            load_case_id=load_case_id,
            variable_id="main-runner-tail-ps-load",
            tack="port",
            target=17.3,
            warning_high=23.76,
            alarm_high=26.4,
        )
        await self.create_reference_value(
            load_case_id=load_case_id,
            variable_id="main-runner-tail-sb-load",
            tack="starboard",
            target=17.3,
            warning_high=23.76,
            alarm_high=26.4,
        )

    async def seed_mutation_target_cases(self) -> None:
        sails = ["full-main", "full-mizzen"]
        await self.create_case_with_mapping(
            name="mutation-upwind-0-10",
            awa=8,
            aws=5,
            sails=sails,
            awa_range_id="upwind",
            aws_range="[0,10)",
        )
        await self.create_case_with_mapping(
            name="mutation-reaching-0-10",
            awa=70,
            aws=5,
            sails=sails,
            awa_range_id="reaching",
            aws_range="[0,10)",
        )
        await self.create_case_with_mapping(
            name="mutation-upwind-10-15",
            awa=10,
            aws=12,
            sails=sails,
            awa_range_id="upwind",
            aws_range="[10,15)",
        )
        await self.create_case_with_mapping(
            name="mutation-reaching-10-15",
            awa=75,
            aws=12,
            sails=sails,
            awa_range_id="reaching",
            aws_range="[10,15)",
        )

    async def seed_sentinel_reference(self, target: float = 777.77) -> None:
        load_case_id = await self.create_case_with_mapping(
            name="fixture-sentinel",
            awa=60,
            aws=35,
            sails=["full-main", "full-mizzen", "blade"],
            awa_range_id="reaching",
            aws_range="[30,40)",
        )
        await self.create_reference_value(
            load_case_id=load_case_id,
            variable_id="main-sheet-load",
            tack="port",
            target=target,
        )


@pytest.fixture
def scenario_factory(sessionmanager: SessionManager) -> ScenarioFactory:
    return ScenarioFactory(sessionmanager)


@pytest.fixture
async def clear_retained_sensor_topics(settings: Settings) -> None:
    async with MqttClient(settings.mqtt_host, settings.mqtt_port) as client:
        topics = {
            *at_sensors.topics,
            *fiber_optic_sensors.topics,
            *sail_system_sensors.topics,
        }
        for topic in topics:
            await client.publish(topic, b"", retain=True)


@pytest.fixture
async def async_client(
    clear_retained_sensor_topics: None,  # noqa: ARG001 - requested for its side effect
) -> AsyncIterator[AsyncClient]:
    if api_dependencies.sessionmanager.initialized:
        await api_dependencies.sessionmanager.close()

    async with (
        LifespanManager(app) as manager,
        AsyncClient(
            transport=ASGITransport(app=manager.app), base_url="http://test"
        ) as client,
    ):
        yield client

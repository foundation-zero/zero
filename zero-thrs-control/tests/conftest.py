import asyncio
import os
import socket
from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, Mock

import pytest

from thrs.orchestration.config import Config
from thrs.persistence.database import PostgresDatabase
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import (
    adsorption_path,
    consumers_path,
    dc_path,
    dhw_path,
    drives_path,
    high_temperature_path,
    pcm_path,
    pvt_path,
    thrusters_path,
)


@pytest.fixture(scope="session")
def settings():
    os.environ["MQTT_HOST"] = "localhost"
    os.environ["MQTT_PORT"] = "1883"
    os.environ["MQTT_DEVICES_TOPIC_PREFIX"] = "test_devices_topic"
    os.environ["MQTT_CONTROLLER_TOPIC_PREFIX"] = "test_controller_topic"
    os.environ["MQTT_SIMULATOR_TOPIC_PREFIX"] = "test_simulation_topic"
    os.environ["MQTT_CONTROL_TOPIC_SUFFIX"] = "control"
    os.environ["MQTT_CONTROLLER_TOPIC_SUFFIX"] = "set"
    os.environ["MQTT_SIMULATOR_TOPIC_SUFFIX"] = "set"
    return Config()


@pytest.fixture(scope="session", autouse=True)
def ensure_default_event_loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        yield
    finally:
        loop.close()
        asyncio.set_event_loop(None)


@pytest.fixture(autouse=True)
def ensure_event_loop_per_test():
    """Ensure sync tests also have a current default loop on Python 3.12+."""
    try:
        asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    yield


@pytest.fixture
def mock_session() -> Mock:
    session = Mock()
    session.add = Mock()
    session.commit = AsyncMock()
    return session


@pytest.fixture
def postgres_db(mock_session: Mock) -> Mock:
    @asynccontextmanager
    async def session_factory() -> AsyncGenerator[Mock]:
        yield mock_session

    session_factory.begin = session_factory  # pyrefly: ignore[missing-attribute]

    postgres_db = Mock(spec=PostgresDatabase)
    postgres_db.session_factory = session_factory
    return postgres_db


# Extracting an FMU takes up to half a second, so each test worker extracts each one
# once. Each test gets it entered, to run a fresh instance that the exit frees again.
@pytest.fixture(scope="session")
def _extracted_thrusters_fmu() -> Fmu:
    return Fmu(thrusters_path)


@pytest.fixture
def thrusters_fmu(_extracted_thrusters_fmu: Fmu) -> Generator[Fmu]:
    with _extracted_thrusters_fmu as fmu:
        yield fmu


@pytest.fixture(scope="session")
def _extracted_pvt_fmu() -> Fmu:
    return Fmu(pvt_path)


@pytest.fixture
def pvt_fmu(_extracted_pvt_fmu: Fmu) -> Generator[Fmu]:
    with _extracted_pvt_fmu as fmu:
        yield fmu


@pytest.fixture(scope="session")
def _extracted_pcm_fmu() -> Fmu:
    return Fmu(pcm_path)


@pytest.fixture
def pcm_fmu(_extracted_pcm_fmu: Fmu) -> Generator[Fmu]:
    with _extracted_pcm_fmu as fmu:
        yield fmu


@pytest.fixture(scope="session")
def _extracted_consumers_fmu() -> Fmu:
    return Fmu(consumers_path)


@pytest.fixture
def consumers_fmu(_extracted_consumers_fmu: Fmu) -> Generator[Fmu]:
    with _extracted_consumers_fmu as fmu:
        yield fmu


@pytest.fixture(scope="session")
def _extracted_adsorption_fmu() -> Fmu:
    return Fmu(adsorption_path)


@pytest.fixture
def adsorption_fmu(_extracted_adsorption_fmu: Fmu) -> Generator[Fmu]:
    with _extracted_adsorption_fmu as fmu:
        yield fmu


@pytest.fixture(scope="session")
def _extracted_drives_fmu() -> Fmu:
    return Fmu(drives_path)


@pytest.fixture
def drives_fmu(_extracted_drives_fmu: Fmu) -> Generator[Fmu]:
    with _extracted_drives_fmu as fmu:
        yield fmu


@pytest.fixture(scope="session")
def _extracted_dc_fmu() -> Fmu:
    return Fmu(dc_path)


@pytest.fixture
def dc_fmu(_extracted_dc_fmu: Fmu) -> Generator[Fmu]:
    with _extracted_dc_fmu as fmu:
        yield fmu


@pytest.fixture(scope="session")
def _extracted_dhw_fmu() -> Fmu:
    return Fmu(dhw_path)


@pytest.fixture
def dhw_fmu(_extracted_dhw_fmu: Fmu) -> Generator[Fmu]:
    with _extracted_dhw_fmu as fmu:
        yield fmu


@pytest.fixture(scope="session")
def _extracted_high_temperature_fmu() -> Fmu:
    return Fmu(high_temperature_path)


@pytest.fixture
def high_temperature_fmu(_extracted_high_temperature_fmu: Fmu) -> Generator[Fmu]:
    with _extracted_high_temperature_fmu as fmu:
        yield fmu


def _mqtt_is_available(host: str, port: int, timeout_s: float = 0.2) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout_s):
            return True
    except OSError:
        return False


def pytest_runtest_setup(item: pytest.Item):
    if "mqtt" not in item.keywords:
        return

    host = os.environ.get("MQTT_HOST", "localhost")
    port = int(os.environ.get("MQTT_PORT", "1883"))
    if not _mqtt_is_available(host, port):
        pytest.skip(f"MQTT broker not available at {host}:{port}")

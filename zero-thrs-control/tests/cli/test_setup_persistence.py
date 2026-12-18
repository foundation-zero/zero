from datetime import timedelta
from unittest import mock

import pytest
from sqlalchemy.exc import OperationalError
from structlog.testing import capture_logs

from thrs.cli.setup import setup_persistence_manager
from thrs.persistence.database import PostgresDatabase
from thrs.persistence.engine import (
    NoopPersistentEngine,
    PostgresPersistentEngine,
)


def _connection_error() -> OperationalError:
    return OperationalError("select 1", {}, Exception("connection refused"))


class _FailingSessionFactory:
    """Stands in for `PostgresDatabase.session_factory` when Postgres can't be reached at all.

    `async with database.session_factory() as session` raises before a session
    is ever obtained.
    """

    def __call__(self):
        return self

    async def __aenter__(self):
        raise _connection_error()

    async def __aexit__(self, *exc_info: object):
        return False


class _WorkingSession:
    async def execute(self, *args: object, **kwargs: object):
        return None


class _WorkingSessionFactory:
    def __call__(self):
        return self

    async def __aenter__(self):
        return _WorkingSession()

    async def __aexit__(self, *exc_info: object):
        return False


def _fake_database(
    session_factory: _FailingSessionFactory | _WorkingSessionFactory,
) -> PostgresDatabase:
    database = mock.Mock(spec=PostgresDatabase)
    database.session_factory = session_factory
    return database


async def test_falls_back_to_noop_when_postgres_is_unreachable():
    database = _fake_database(_FailingSessionFactory())

    with capture_logs() as logs:
        manager = await setup_persistence_manager(
            database,
            module_persistence_enabled=True,
            allow_boot_without_persistence_having_active_postgres=True,
        )

    assert isinstance(manager._persistence_engine, NoopPersistentEngine)
    assert {
        "event": "Postgres is not reachable - module persistence disabled",
        "log_level": "warning",
    } in logs

    # And, concretely: nothing is loaded, so modules start from their defaults.
    assert await manager.load("dhw") is None


async def test_uses_postgres_engine_when_reachable():
    database = _fake_database(_WorkingSessionFactory())

    manager = await setup_persistence_manager(database, module_persistence_enabled=True)

    assert isinstance(manager._persistence_engine, PostgresPersistentEngine)


async def test_uses_the_persist_managers_own_default_heartbeat():
    """`setup_persistence_manager` doesn't configure a heartbeat.

    It always builds a `PersistManager` at that class's own default (60s).
    """
    database = _fake_database(_WorkingSessionFactory())

    manager = await setup_persistence_manager(database, module_persistence_enabled=True)

    assert manager._heartbeat == timedelta(seconds=60)


async def test_stays_noop_when_persistence_disabled_even_if_postgres_is_up():
    database = _fake_database(_WorkingSessionFactory())

    manager = await setup_persistence_manager(
        database, module_persistence_enabled=False
    )

    assert isinstance(manager._persistence_engine, NoopPersistentEngine)


async def test_stays_noop_without_a_database():
    manager = await setup_persistence_manager(None, module_persistence_enabled=True)

    assert isinstance(manager._persistence_engine, NoopPersistentEngine)


async def test_raises_when_postgres_unreachable_and_boot_without_persistence_disallowed():
    database = _fake_database(_FailingSessionFactory())

    with pytest.raises(RuntimeError, match="refusing to boot"):
        await setup_persistence_manager(
            database,
            module_persistence_enabled=True,
            allow_boot_without_persistence_having_active_postgres=False,
        )

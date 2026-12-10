from typing import Any, cast
from unittest import mock

from tests.helpers.modules import ConfigurableControllerState, ConfigurableParameters
from tests.orchestration.simples import SimpleInOut
from thrs.orchestration.module import Module
from thrs.persistence.engine import (
    InMemoryPersistentEngine,
    NoopPersistentEngine,
)
from thrs.persistence.manager import PersistManager
from thrs.persistence.module_snapshot import ModulePersistenceSnapshot
from thrs.runtime.liveness import Liveness
from thrs.runtime.runners.control import ControlRunner


def make_module(name: str, setpoint: float = 50.0) -> mock.AsyncMock:
    """A module whose tick sends a controller state with the given setpoint."""
    module = mock.AsyncMock()
    module.name = name
    module.sync_control_channels_state.return_value = None
    module.tick.return_value = (
        mock.sentinel.control_values,
        ConfigurableControllerState(
            parameters=ConfigurableParameters(setpoint=setpoint)
        ),
    )
    return module


def make_runner(
    modules: list[mock.AsyncMock], store: InMemoryPersistentEngine
) -> ControlRunner[SimpleInOut]:
    persistence = PersistManager(store)
    return ControlRunner(
        cast(list[Module[Any, Any, Any, Any, Any]], modules),
        mock.Mock(spec=Liveness),
        persistence,
    )


async def test_control_runner_persists_the_controller_state_a_tick_sends():
    store = InMemoryPersistentEngine()
    runner = make_runner([make_module("dhw", setpoint=55.0)], store)

    await runner.tick()

    assert store.snapshots["dhw"] == ModulePersistenceSnapshot(
        parameters={"setpoint": 55.0}, control_mode="manual"
    )


async def test_control_runner_does_not_rewrite_unchanged_snapshot():
    store = InMemoryPersistentEngine()
    store.save = mock.AsyncMock(wraps=store.save)  # pyrefly: ignore[method-assign]
    runner = make_runner([make_module("dhw")], store)

    await runner.tick()
    await runner.tick()

    assert store.save.await_count == 1


async def test_control_runner_runs_with_persistence_disabled():
    """`module_persistence` off in the CLI still wires up a PersistManager, backed by a no-op engine.

    The runner never has to special-case a missing persistence manager.
    """
    module = make_module("dhw")
    persistence = PersistManager(NoopPersistentEngine())
    runner = ControlRunner(
        cast(list[Module[Any, Any, Any, Any, Any]], [module]),
        mock.Mock(spec=Liveness),
        persistence,
    )

    await runner.tick()

    assert module.tick.await_count == 1

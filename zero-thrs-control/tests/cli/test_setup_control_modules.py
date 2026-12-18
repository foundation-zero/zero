from datetime import datetime
from typing import Any
from unittest import mock

import pytest
from structlog.testing import capture_logs

from tests.helpers.modules import (
    CONFIGURABLE_MODULE_DESCRIPTION,
    ConfigurableModule,
    ConfigurableParameters,
)
from thrs.cli.setup import setup_control_modules
from thrs.control.state import AutomationMode
from thrs.orchestration.comms import MqttConnector
from thrs.orchestration.config import Config
from thrs.persistence.engine import InMemoryPersistentEngine
from thrs.persistence.manager import PersistManager
from thrs.persistence.module_snapshot import ModulePersistenceSnapshot

DEFAULTS = ConfigurableParameters()


async def build_module(
    settings: Config,
    stored: ModulePersistenceSnapshot | None = None,
) -> ConfigurableModule:
    store = InMemoryPersistentEngine({"test": stored} if stored is not None else {})
    [module] = await setup_control_modules(
        MqttConnector(mock.AsyncMock()),
        settings,
        {"test": CONFIGURABLE_MODULE_DESCRIPTION},
        datetime.now,
        PersistManager(store),
    )
    return module


async def test_a_module_without_stored_config_starts_from_defaults_in_manual(
    settings: Config,
):
    module = await build_module(settings)

    _, state = await module.tick(None)
    assert state.parameters == DEFAULTS
    assert state.automation_mode == AutomationMode(mode="manual")


async def test_a_module_starts_from_its_stored_config(settings: Config):
    stored = ModulePersistenceSnapshot(
        parameters={"setpoint": 60.0}, control_mode="automatic"
    )
    module = await build_module(settings, stored)

    _, state = await module.tick(None)
    assert state.parameters == ConfigurableParameters(setpoint=60.0)
    assert state.automation_mode == AutomationMode(mode="automatic")


# --- Excessive / adversarial input handling -----------------------------------
#
# A corrupt or malicious row in the persistence store must never end up in a
# running module, so it must never be published over MQTT either. A stored row
# can also stop validating when a module's parameters change between releases.
# Either way the module starts from its defaults in manual, and the others still
# start from their stored config.


@pytest.mark.parametrize(
    "bad_parameters",
    [
        pytest.param({"setpoint": 1_000_000.0}, id="wildly-out-of-bound-high"),
        pytest.param({"setpoint": -1_000_000.0}, id="wildly-out-of-bound-low"),
        pytest.param({"setpoint": float("inf")}, id="infinity"),
        pytest.param({"setpoint": float("-inf")}, id="negative-infinity"),
        pytest.param({"setpoint": float("nan")}, id="nan"),
        pytest.param({"setpoint": "warm"}, id="wrong-type-string"),
        pytest.param({"setpoint": None}, id="wrong-type-none"),
        pytest.param({"setpoint": [1, 2, 3]}, id="wrong-type-list"),
        pytest.param({"setpoint": {"nested": True}}, id="wrong-type-dict"),
    ],
)
async def test_bad_stored_parameters_start_the_module_from_defaults_in_manual(
    settings: Config, bad_parameters: dict[str, Any]
):
    stored = ModulePersistenceSnapshot(
        parameters=bad_parameters, control_mode="automatic"
    )
    with capture_logs() as logs:
        module = await build_module(settings, stored)
        _, state = await module.tick(None)

    assert state.parameters == DEFAULTS
    assert state.automation_mode == AutomationMode(mode="manual")
    [warning] = [entry for entry in logs if entry["log_level"] == "warning"]
    assert (
        warning["event"]
        == "Stored config for module no longer validates, starting from defaults in manual"
    )
    assert warning["module"] == "test"
    assert "validation error" in warning["error"]


async def test_a_bad_stored_config_leaves_the_other_modules_on_their_stored_config(
    settings: Config,
):
    store = InMemoryPersistentEngine(
        {
            "bad": ModulePersistenceSnapshot(
                parameters={"setpoint": 1_000_000.0}, control_mode="automatic"
            ),
            "good": ModulePersistenceSnapshot(
                parameters={"setpoint": 60.0}, control_mode="automatic"
            ),
        }
    )
    bad, good = await setup_control_modules(
        MqttConnector(mock.AsyncMock()),
        settings,
        {
            "bad": CONFIGURABLE_MODULE_DESCRIPTION,
            "good": CONFIGURABLE_MODULE_DESCRIPTION,
        },
        datetime.now,
        PersistManager(store),
    )

    _, bad_state = await bad.tick(None)
    _, good_state = await good.tick(None)
    assert bad_state.parameters == DEFAULTS
    assert bad_state.automation_mode == AutomationMode(mode="manual")
    assert good_state.parameters == ConfigurableParameters(setpoint=60.0)
    assert good_state.automation_mode == AutomationMode(mode="automatic")


@pytest.mark.parametrize(
    "parameters",
    [
        pytest.param({}, id="missing-field-falls-back-to-default"),
        pytest.param({"unexpected_field": "surprise"}, id="unknown-extra-field-only"),
    ],
)
async def test_stored_parameters_that_validate_via_field_defaults_are_accepted(
    settings: Config, parameters: dict[str, str]
):
    """Missing fields fall back to the model's own default, and unrecognized extra fields are ignored.

    Neither is a validation failure.
    """
    module = await build_module(
        settings, ModulePersistenceSnapshot(parameters=parameters)
    )

    _, state = await module.tick(None)
    assert state.parameters == DEFAULTS


async def test_a_malformed_stored_mode_starts_the_module_from_defaults_in_manual(
    settings: Config,
):
    """A snapshot bypassing normal validation must not smuggle an unrecognized mode into the module.

    Such a snapshot is a hand-edited or truncated DB row, for example.
    """
    corrupt = ModulePersistenceSnapshot.model_construct(
        parameters={"setpoint": 60.0},
        control_mode="deleted-enum-value",  # pyrefly: ignore[bad-argument-type]
    )
    with capture_logs() as logs:
        module = await build_module(settings, corrupt)
        _, state = await module.tick(None)

    assert state.parameters == DEFAULTS
    assert state.automation_mode == AutomationMode(mode="manual")
    [warning] = [entry for entry in logs if entry["log_level"] == "warning"]
    assert (
        warning["event"]
        == "Stored config for module no longer validates, starting from defaults in manual"
    )
    assert warning["module"] == "test"
    assert "validation error" in warning["error"]

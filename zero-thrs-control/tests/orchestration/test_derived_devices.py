import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from thrs.cli.setup import initial_control_values
from thrs.input_output.base import get_topic_override
from thrs.orchestration.comms import SimulationChannels
from thrs.orchestration.config import Config
from thrs.runtime.descriptions.simulation import MODES, ModeName, lookup_mode
from thrs.spec.recording_connector import RecordingConnector

MARPOWER_SPEC = Path(__file__).parents[3] / "specs" / "marpower.json"

SIMULATION_MODES = [
    mode.name for mode in MODES if mode.simulation_description is not None
]


@pytest.mark.parametrize("mode_name", SIMULATION_MODES)
def test_every_derived_simulation_value_reaches_a_device_topic(mode_name: ModeName):
    mode = lookup_mode(mode_name)
    description = mode.simulation_description
    assert description is not None
    sensor_fields = {
        name
        for module in mode.control_modules.values()
        for name in module.sensor_values_cls.model_fields
    }

    unpublished = [
        name
        for values_cls in (
            type(description.simulation_inputs),
            description.simulation_outputs_cls,
        )
        for name, field in values_cls.model_computed_fields.items()
        if name not in sensor_fields and get_topic_override(field).path is None
    ]

    assert unpublished == []


@pytest.mark.parametrize("mode_name", SIMULATION_MODES)
def test_derived_device_topics_are_devices_no_module_publishes(
    settings: Config, mode_name: ModeName
):
    mode = lookup_mode(mode_name)
    description = mode.simulation_description
    assert description is not None
    marpower_addresses = {
        channel["address"]
        for channel in json.loads(MARPOWER_SPEC.read_text())["channels"].values()
    }

    SimulationChannels(
        RecordingConnector(settings),
        settings,
        {
            name: module.sensor_values_cls
            for name, module in mode.control_modules.items()
        },
        {
            name: module.control_values_cls
            for name, module in mode.control_modules.items()
        },
        type(description.simulation_inputs),
        description.simulation_outputs_cls,
        initial_control_values(mode.control_modules, datetime.now(UTC)),
    )

    derived_topics = {
        f"marpower/{path}"
        for values_cls in (
            type(description.simulation_inputs),
            description.simulation_outputs_cls,
        )
        for field in values_cls.model_computed_fields.values()
        if (path := get_topic_override(field).path) is not None
    }
    assert derived_topics <= marpower_addresses

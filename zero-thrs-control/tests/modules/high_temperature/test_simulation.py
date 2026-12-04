from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pytest import fixture

from tests.helpers.simulation_inputs import simulator_input_field_setters
from tests.modules.high_temperature.conftest import HighTemperatureSimulation
from thrs.control.modules.consumers.io import ConsumersSensorValues
from thrs.control.modules.high_temperature.io import (
    HighTemperatureSimulationInputs,
    HighTemperatureSimulationOutputs,
)
from thrs.control.modules.pcm.io import PcmSensorValues
from thrs.control.modules.pvt.io import PvtSensorValues
from thrs.control.modules.thrusters.io import ThrustersSensorValues
from thrs.input_output.base import CombinedValues
from thrs.orchestration.module import ModuleDescription
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import high_temperature_path


@fixture(
    params=list(
        simulator_input_field_setters(
            HighTemperatureSimulationInputs,
            ignore=[
                ("thrusters_seawater_supply", "flow"),
                ("pvt_seawater_supply", "flow"),
                ("pcm_freshwater_supply", "flow"),
            ],  # Do not throw an exception
        )
    )
)
def incorrect_simulation_inputs(
    simulation_inputs: HighTemperatureSimulationInputs, request: pytest.FixtureRequest
) -> HighTemperatureSimulationInputs:
    request.param(simulation_inputs, -9e7)
    return simulation_inputs


def test_high_temperature_simulation_inputs(
    modules: dict[str, ModuleDescription[Any, Any, Any, Any, Any]],
    simulation: HighTemperatureSimulation,
    incorrect_simulation_inputs: HighTemperatureSimulationInputs,
):
    with Fmu(high_temperature_path) as fmu:
        simulation = Simulation(
            {
                "thrusters": ThrustersSensorValues,
                "pvt": PvtSensorValues,
                "pcm": PcmSensorValues,
                "consumers": ConsumersSensorValues,
            },
            HighTemperatureSimulationOutputs,
            fmu,
            incorrect_simulation_inputs,
            datetime.now(UTC),
            timedelta(seconds=1),
        )

        with pytest.raises(Exception):
            for _i in range(300):
                simulation.tick(
                    CombinedValues(
                        {
                            module_name: module.control(
                                module.parameters_cls(), simulation.time
                            ).initial()[0]
                            for module_name, module in modules.items()
                        }
                    )
                )


def test_high_temperature_simulation_ticks(
    modules: dict[str, ModuleDescription[Any, Any, Any, Any, Any]],
    simulation: HighTemperatureSimulation,
):
    result = simulation.tick(
        CombinedValues(
            {
                module_name: module.control(
                    module.parameters_cls(), simulation.time
                ).initial()[0]
                for module_name, module in modules.items()
            }
        )
    )

    pcm_sensor_values = result.sensor_values.values["pcm"]
    assert isinstance(pcm_sensor_values, PcmSensorValues)
    assert pcm_sensor_values.freshwater_temperature_pcm_supply.temperature.value == (
        result.simulation_inputs.pcm_freshwater_supply.temperature.value
    )

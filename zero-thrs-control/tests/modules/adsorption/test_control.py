from datetime import datetime, timedelta

import pytest

from tests.helpers.controllers import integral
from tests.modules.adsorption.conftest import AdsorptionSimulation
from thrs.control.modules.adsorption.control import (
    AdsorptionControl,
    AdsorptionControlMode,
    AdsorptionParameters,
)
from thrs.control.modules.adsorption.io import (
    AdsorptionSensorValues,
    AdsorptionSimulationInputs,
    AdsorptionSimulationOutputs,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.simulation import (
    AdsorptionChiller,
    Boundary,
    TemperatureBoundary,
)
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu


def test_state_mode_switches(
    control: AdsorptionControl,
    simulation: AdsorptionSimulation,
    simulation_inputs: AdsorptionSimulationInputs,
):
    # start with cooling demand and insufficient heat
    simulation_inputs.adsorption_available_hot_temperature.temperature.value = (
        control.parameters.adsorption_hot_minimum - 1
    )
    simulation_inputs.adsorption_available_cold_temperature.temperature.value = (
        control.parameters.adsorption_cold_trigger + 1
    )

    result = simulation.tick(control.initial()[0])
    control_values, _ = control.control(result.sensor_values)

    assert control.mode == AdsorptionControlMode(mode="idle")
    result = simulation.tick(control_values)

    # higher but still insufficient heat to trigger cooling
    simulation_inputs.adsorption_available_hot_temperature.temperature.value = (
        control.parameters.adsorption_hot_minimum + 1
    )
    simulation_inputs.adsorption_available_cold_temperature.temperature.value = (
        control.parameters.adsorption_cold_trigger + 1
    )

    for _i in range(10):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="idle")

    # sufficient heat
    simulation_inputs.adsorption_available_hot_temperature.temperature.value = (
        control.parameters.adsorption_hot_trigger + 1
    )

    for _i in range(10):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="cooling")

    # sufficient but lower heat
    simulation_inputs.adsorption_available_hot_temperature.temperature.value = (
        control.parameters.adsorption_hot_minimum + 1
    )

    for _i in range(10):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="cooling")

    # insufficient heat
    simulation_inputs.adsorption_available_hot_temperature.temperature.value = (
        control.parameters.adsorption_hot_minimum - 1
    )

    for _i in range(10):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="idle")

    # sufficient heat but no cooling demand
    simulation_inputs.adsorption_available_hot_temperature.temperature.value = (
        control.parameters.adsorption_hot_trigger + 1
    )
    simulation_inputs.adsorption_available_cold_temperature.temperature.value = (
        control.parameters.adsorption_cold_minimum - 1
    )

    for _i in range(10):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="idle")

    # insufficient cooling demand
    simulation_inputs.adsorption_available_cold_temperature.temperature.value = (
        control.parameters.adsorption_cold_trigger - 1
    )

    for _i in range(10):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="idle")

    # sufficient cooling demand to trigger cooling
    simulation_inputs.adsorption_available_cold_temperature.temperature.value = (
        control.parameters.adsorption_cold_trigger + 1
    )

    for _i in range(10):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="cooling")

    # sufficient cooling demand
    simulation_inputs.adsorption_available_cold_temperature.temperature.value = (
        control.parameters.adsorption_cold_minimum + 1
    )

    for _i in range(10):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="cooling")

    # no cooling demand
    simulation_inputs.adsorption_available_cold_temperature.temperature.value = (
        control.parameters.adsorption_cold_minimum - 1
    )

    for _i in range(10):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="idle")


def test_adsorption_cooling(
    control: AdsorptionControl, simulation: AdsorptionSimulation
):
    result = simulation.tick(control.initial()[0])

    for _i in range(10):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="cooling")

    for _i in range(100):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert (
        result.sensor_values.adsorption_chiller.temperature_waste_in.value
        < result.sensor_values.adsorption_chiller.temperature_waste_out.value
    )
    assert (
        result.sensor_values.adsorption_chiller.temperature_cold_in.value
        > result.sensor_values.adsorption_chiller.temperature_cold_out.value
    )
    assert (
        result.sensor_values.adsorption_chiller.temperature_hot_in.value
        > result.sensor_values.adsorption_chiller.temperature_hot_out.value
    )


def test_waste_recovery(
    control: AdsorptionControl,
    simulation: AdsorptionSimulation,
    simulation_inputs: AdsorptionSimulationInputs,
):
    simulation_inputs.adsorption_dhw_supply.temperature.value = 20
    control.parameters.waste_recovery_temperature_setpoint = 40
    control.parameters.waste_cooling_temperature_setpoint = 60

    result = simulation.tick(control.initial()[0])

    for _i in range(100):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="cooling")

    for _i in range(5 * 60):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

        assert (
            result.sensor_values.adsorption_chiller.temperature_waste_out.value
            == pytest.approx(
                control.parameters.waste_recovery_temperature_setpoint, abs=10
            )  # Very high margin due to fluctuating temperatures
        )


def test_waste_cooling(adsorption_fmu: Fmu):
    simulation_inputs = AdsorptionSimulationInputs(
        adsorption_cooling_supply=TemperatureBoundary(temperature=Stamped.stamp(20.0)),
        adsorption_seawater_supply=Boundary(
            temperature=Stamped.stamp(10.0), flow=Stamped.stamp(64.0)
        ),
        adsorption_available_cold_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(20.0)
        ),
        adsorption_available_hot_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(65.0)
        ),
        adsorption_available_seawater_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(30.0)
        ),
        adsorption_chiller=AdsorptionChiller(free_cooling=Stamped.stamp(False)),
        adsorption_consumers_supply=Boundary(
            temperature=Stamped.stamp(60.0), flow=Stamped.stamp(42.0)
        ),
        adsorption_dhw_supply=Boundary(
            temperature=Stamped.stamp(10.0), flow=Stamped.stamp(45.0)
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )
    parameters = AdsorptionParameters(
        waste_recovery_temperature_setpoint=10,
        waste_cooling_temperature_setpoint=20,
    )

    simulation = Simulation(
        AdsorptionSensorValues,
        AdsorptionSimulationOutputs,
        adsorption_fmu,
        simulation_inputs,
        datetime.fromtimestamp(0),
        timedelta(seconds=1),
    )
    control = AdsorptionControl(parameters, simulation.time)

    result = simulation.tick(control.initial()[0])

    for _i in range(100):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="cooling")

    for _i in range(5 * 60):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)

        assert (
            result.sensor_values.adsorption_chiller.temperature_waste_in.value
            == pytest.approx(
                control.parameters.waste_cooling_temperature_setpoint,
                abs=12,  # Very high margin due to fluctuating temperatures
            )
        )


def test_cooling_again_starts_the_controllers_from_the_valve_positions_left(
    control: AdsorptionControl,
    simulation: AdsorptionSimulation,
    simulation_inputs: AdsorptionSimulationInputs,
):
    control.update_parameters(AdsorptionParameters(hot_supply_temperature_setpoint=50))
    result = simulation.tick(control.initial()[0])
    for _i in range(60):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)
    assert control.mode == AdsorptionControlMode(mode="cooling")

    simulation_inputs.adsorption_available_hot_temperature.temperature.value = (
        control.parameters.adsorption_hot_minimum - 1
    )
    for _i in range(60):
        control_values, _ = control.control(result.sensor_values)
        result = simulation.tick(control_values)
    assert control.mode == AdsorptionControlMode(mode="idle")
    left_values = control_values.model_copy(deep=True)
    left_positions = [
        left_values.adsorption_mix_hot.setpoint.value,
        left_values.adsorption_flowcontrol_waste.setpoint.value,
        left_values.adsorption_mix_waste.setpoint.value,
    ]
    assert all(0 < position < 1 for position in left_positions)

    simulation_inputs.adsorption_available_hot_temperature.temperature.value = (
        control.parameters.adsorption_hot_trigger + 1
    )
    for _i in range(60):
        _, controller_state = control.control(result.sensor_values)
        if control.mode == AdsorptionControlMode(mode="cooling"):
            break
        result = simulation.tick(control_values)

    assert control.mode == AdsorptionControlMode(mode="cooling")
    assert [
        integral(controller_state.adsorption_hot_mix_controller),
        integral(controller_state.adsorption_recovery_controller),
        integral(controller_state.adsorption_waste_cooling_controller),
    ] == pytest.approx(left_positions)


def test_engaging_while_cooling_continues_from_the_applied_values(
    control: AdsorptionControl, simulation: AdsorptionSimulation
):
    result = simulation.tick(control.initial()[0])
    for _i in range(60):
        applied, _ = control.control(result.sensor_values)
        result = simulation.tick(applied)
    assert control.mode == AdsorptionControlMode(mode="cooling")

    engaged = AdsorptionControl(AdsorptionParameters(), simulation.time, applied)
    _, controller_state = engaged.control(result.sensor_values)

    assert engaged.mode == AdsorptionControlMode(mode="cooling")
    assert integral(controller_state.adsorption_hot_mix_controller) == pytest.approx(
        applied.adsorption_mix_hot.setpoint.value
    )
    assert integral(controller_state.adsorption_recovery_controller) == pytest.approx(
        applied.adsorption_flowcontrol_waste.setpoint.value
    )
    assert integral(
        controller_state.adsorption_waste_cooling_controller
    ) == pytest.approx(applied.adsorption_mix_waste.setpoint.value)

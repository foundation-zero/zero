import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from thrs.input_output.base import Stamped
from thrs.input_output.definitions import control, sensor
from thrs.input_output.definitions.wire_context import (
    AMCS_RECEIVE_CONTEXT,
    AMCS_WRITE_CONTEXT,
)

TIMESTAMP = datetime(2026, 11, 25, 10, 0, tzinfo=UTC)

# What zero-termodinamica publishes on termodinamica/heat-pump
READING = {
    "power": 1,
    "setpoint_temperature": 65.0,
    "temperature": 58.4,
    "compressor_speed": 42.0,
    "water_pump_speed": 80.0,
    "active_error": 0,
    "status": 3,
    "TimeStamp": "2026-11-25T10:00:00+00:00",
}


def _heat_pump(on: bool, temperature_setpoint: float) -> control.HeatPump:
    return control.HeatPump(
        on=Stamped(value=on, timestamp=TIMESTAMP),
        temperature_setpoint=Stamped(value=temperature_setpoint, timestamp=TIMESTAMP),
    )


def test_sensor_reads_the_reading():
    heat_pump = sensor.Heatpump.model_validate_json(json.dumps(READING))

    assert heat_pump.on == Stamped(value=True, timestamp=TIMESTAMP)
    assert heat_pump.compressor_speed == Stamped(value=0.42, timestamp=TIMESTAMP)


def test_actuated_values_are_read_from_the_reading():
    heat_pump = control.HeatPump.model_validate_json(
        json.dumps(READING), context=AMCS_RECEIVE_CONTEXT
    )

    assert heat_pump == _heat_pump(True, 65.0)


@pytest.mark.parametrize("key", ["power", "compressor_speed"])
def test_sensor_fails_on_a_null_reading(key: str):
    with pytest.raises(ValidationError):
        sensor.Heatpump.model_validate_json(json.dumps({**READING, key: None}))


@pytest.mark.parametrize("key", ["power", "setpoint_temperature"])
def test_actuated_values_fail_on_a_null_reading(key: str):
    reading = json.dumps({**READING, key: None})

    with pytest.raises(ValidationError):
        control.HeatPump.model_validate_json(reading, context=AMCS_RECEIVE_CONTEXT)


def test_command_is_written_as_the_bridge_takes_it():
    command = _heat_pump(True, 65.0).model_dump_json(
        by_alias=True, context=AMCS_WRITE_CONTEXT
    )

    assert json.loads(command) == {"power": True, "setpoint_temperature": 65.0}


def test_command_is_stamped_when_it_arrives():
    before = datetime.now(UTC)

    heat_pump = control.HeatPump.model_validate_json(
        '{"power": false, "setpoint_temperature": 55.0}', context=AMCS_WRITE_CONTEXT
    )

    assert heat_pump.on.value is False
    assert heat_pump.temperature_setpoint.value == 55.0
    assert heat_pump.on.timestamp >= before


def test_simulated_reading_is_read_back():
    """The simulation publishes the sensor and actuated values merged on one topic."""
    heat_pump = _heat_pump(False, 60.0)
    sensor_heat_pump = sensor.Heatpump(
        on=heat_pump.on,
        compressor_speed=Stamped(value=0.25, timestamp=TIMESTAMP),
    )
    reading = {
        **json.loads(sensor_heat_pump.model_dump_json(by_alias=True)),
        **json.loads(
            heat_pump.model_dump_json(by_alias=True, context=AMCS_RECEIVE_CONTEXT)
        ),
    }

    assert reading["power"] == 0
    assert reading["compressor_speed"] == 25
    assert sensor.Heatpump.model_validate(reading) == sensor_heat_pump
    assert (
        control.HeatPump.model_validate(reading, context=AMCS_RECEIVE_CONTEXT)
        == heat_pump
    )


def test_control_values_keep_their_own_shape():
    """Without a wire context, as on thrs/controller/dhw/control-values."""
    heat_pump = _heat_pump(True, 65.0)
    payload = heat_pump.model_dump_json(by_alias=True)

    assert set(json.loads(payload)) == {"On", "TemperatureSetpoint"}
    assert control.HeatPump.model_validate_json(payload) == heat_pump

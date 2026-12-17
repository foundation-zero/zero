import pytest

from thrs.control.modules.drives.io import DrivesSensorValues
from thrs.input_output.base import Stamped, StampedWithSource, ThrsValues
from thrs.input_output.definitions import sensor
from thrs.input_output.definitions.units import WATER_HEAT_TRANSFER_CONVERSION


def test_heat_transfer_device_heat_in_watts():
    pcm = sensor.HeatTransferDevice.from_links(
        ThrsValues(),
        temperature_supply=Stamped.stamp(70.0),
        temperature_return=Stamped.stamp(50.0),
        flow=Stamped.stamp(5.0),
        heat_transfer_conversion=WATER_HEAT_TRANSFER_CONVERSION,
    )

    assert pcm.delta_t.value == -20.0
    assert pcm.heat.value == 5.0 * -20.0 * WATER_HEAT_TRANSFER_CONVERSION


@pytest.mark.parametrize(
    ("temp_in", "temp_out", "flow", "delta_t", "heat"),
    [
        (10, 10, 10, 0, 0),
        (10, 20, 10, 10, 6973.333333333333),
        (None, None, 0, None, 0),
        (None, None, 10, None, None),
        (10, 20, None, 10, None),
        (10, 10, None, 0, 0),
        (10, None, None, None, None),
        (None, None, None, None, None),
    ],
    ids=(
        "Zero delta",
        "Normal",
        "Delta unknown, zero flow",
        "Delta unknown, normal flow",
        "Delta, flow unknown",
        "Zero delta, flow unknown",
        "Most unknown",
        "All unknown",
    ),
)
def test_heat_transfer_device_from_links(
    temp_in: float | None,
    temp_out: float | None,
    flow: float | None,
    delta_t: int | None,
    heat: float | None,
):
    pcm = sensor.HeatTransferDevice.from_links(
        ThrsValues(),
        temperature_supply=Stamped.stamp(temp_in),
        temperature_return=Stamped.stamp(temp_out),
        flow=Stamped.stamp(flow),
        heat_transfer_conversion=WATER_HEAT_TRANSFER_CONVERSION,
    )

    assert pcm.delta_t.value == delta_t
    assert pcm.temperature_return.value == temp_out
    assert pcm.flow.value == flow
    assert pcm.temperature_supply.value == temp_in
    assert pcm.heat.value == heat


@pytest.mark.parametrize(
    (
        "temp_in",
        "temp_out",
        "flow",
        "position_rel",
        "delta_t",
        "heat",
        "flow_return",
        "temp_out_return",
    ),
    [
        (10, 10, 10, 1, 0, 0, 0, None),
        (10, 20, 10, 1, 0, 0, 0, None),
        (None, None, 0, 1, 0, 0, 0, None),
        (None, None, 10, 1, 0, 0, 0, None),
        (10, 20, None, 1, 0, 0, 0, None),
        (10, 10, None, 1, 0, 0, 0, None),
        (10, None, None, 1, 0, 0, 0, None),
        (None, None, None, 1, 0, 0, 0, None),
        (10, 10, 10, 0.5, None, 0, None, None),
        (10, 20, 10, 0.5, None, 6973.333333333333, None, None),
        (None, None, 0, 0.5, None, 0, None, None),
        (None, None, 10, 0.5, None, None, None, None),
        (10, 20, None, 0.5, None, None, None, None),
        (10, 10, None, 0.5, None, 0, None, None),
        (10, None, None, 0.5, None, None, None, None),
        (None, None, None, 0.5, None, None, None, None),
        (10, 10, 10, 0, 0, 0, 10, 10),
        (10, 20, 10, 0, 10, 6973.333333333333, 10, 20),
        (None, None, 0, 0, None, 0, 0, None),
        (None, None, 10, 0, None, None, 10, None),
        (10, 20, None, 0, 10, None, None, 20),
        (10, 10, None, 0, 0, 0, None, 10),
        (10, None, None, 0, None, None, None, None),
        (None, None, None, 0, None, None, None, None),
    ],
)
def test_heat_transfer_device_from_links_with_mix_valve(
    temp_in: float | None,
    temp_out: float | None,
    flow: float | None,
    position_rel: float,
    delta_t: int | None,
    heat: float | None,
    flow_return: int | None,
    temp_out_return: int | None,
):
    pcm = sensor.HeatTransferDevice.from_links_with_mix_valve(
        ThrsValues(),
        temperature_supply=Stamped.stamp(temp_in),
        temperature_return=Stamped.stamp(temp_out),
        flow=Stamped.stamp(flow),
        mix_valve=sensor.Valve(position_rel=Stamped.stamp(position_rel)),
        heat_transfer_conversion=WATER_HEAT_TRANSFER_CONVERSION,
    )

    assert pcm.delta_t.value == delta_t
    assert pcm.temperature_return.value == temp_out_return
    assert pcm.flow.value == flow_return
    assert pcm.temperature_supply.value == temp_in
    assert pcm.heat.value == heat


def test_a_link_gives_its_fields_reading_and_yard_tag():
    values = DrivesSensorValues.initial()
    values.drives_temperature_supply.temperature = Stamped.stamp(40.0)
    values.drives_temperature_propdrive_aft1_return.temperature = Stamped.stamp(55.0)
    values.drives_flow_propdrive_aft1.flow = Stamped.stamp(5.0)

    heat = sensor.HeatTransferDevice.from_links(
        values,
        temperature_supply=lambda values: values.drives_temperature_supply.temperature,
        temperature_return=lambda values: (
            values.drives_temperature_propdrive_aft1_return.temperature
        ),
        flow=lambda values: values.drives_flow_propdrive_aft1.flow,
        heat_transfer_conversion=WATER_HEAT_TRANSFER_CONVERSION,
    )

    assert (heat.temperature_supply.value, heat.temperature_return.value) == (40, 55)
    assert heat.temperature_supply.source == _yard_tag("drives_temperature_supply")
    assert heat.temperature_return.source == _yard_tag(
        "drives_temperature_propdrive_aft1_return"
    )
    assert heat.flow.source == _yard_tag("drives_flow_propdrive_aft1")


def test_a_reading_that_is_no_field_is_unknown_without_a_value_calculated_with_one():
    values = DrivesSensorValues.initial()

    heat = sensor.HeatTransferDevice.from_links(
        values,
        temperature_supply=lambda values: values.drives_temperature_supply.temperature,
        temperature_return=Stamped.stamp(None),
        flow=Stamped.stamp(0.0),
        heat_transfer_conversion=WATER_HEAT_TRANSFER_CONVERSION,
    )

    assert heat.temperature_return.source == "unknown"
    assert heat.flow.source == "calculated"


def test_a_reading_that_carries_a_source_keeps_it():
    heat = sensor.HeatTransferDevice.from_links(
        ThrsValues(),
        temperature_supply=Stamped.stamp(30.0),
        temperature_return=StampedWithSource.stamp(40.0, "elsewhere"),
        flow=Stamped.stamp(1.0),
        heat_transfer_conversion=WATER_HEAT_TRANSFER_CONVERSION,
    )

    assert heat.temperature_return.source == "elsewhere"


def _yard_tag(field: str) -> str:
    extra = DrivesSensorValues.model_fields[field].json_schema_extra
    assert isinstance(extra, dict)
    yard_tag = extra["yard_tag"]
    assert isinstance(yard_tag, str)
    return yard_tag

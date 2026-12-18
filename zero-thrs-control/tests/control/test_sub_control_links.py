"""Each sub-control's Links agree with how its module builds the sub-control's models.

The Sensor values pairs must read the very components the module hands the
group. The Parameters pairs must read the values it hands the group, which the
Parameters below make different for each group.
"""

import pytest

from thrs.control.declarations import SubControlLinks
from thrs.control.modules.dc.control import (
    ConvertersLinks,
    DcControl,
    DcParameters,
    brightloops_aft_parameters,
    brightloops_fwd_parameters,
    ugrids_parameters,
)
from thrs.control.modules.dc.converters import (
    ConvertersParameters,
    ConvertersSensorValues,
)
from thrs.control.modules.dc.io import DcSensorValues
from thrs.control.modules.pvt.control import (
    PvtControl,
    PvtGroupLinks,
    PvtParameters,
    aft_pvt_group_parameters,
    main_pvt_group_parameters,
    owners_pvt_group_parameters,
)
from thrs.control.modules.pvt.group import PvtGroupParameters, PvtGroupSensorValues
from thrs.control.modules.pvt.io import PvtSensorValues
from thrs.input_output.base import ThrsValues


def _assert_agree[
    GroupSensorValues: ThrsValues,
    GroupControlValues: ThrsValues,
    GroupParameters: ThrsValues,
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
](
    links: SubControlLinks[
        GroupSensorValues,
        GroupControlValues,
        GroupParameters,
        SensorValues,
        ControlValues,
        Parameters,
    ],
    group_sensor_values: GroupSensorValues,
    sensor_values: SensorValues,
    group_parameters: GroupParameters,
    parameters: Parameters,
) -> None:
    for group, module in links.sensor_values:
        reads = module if isinstance(module, list) else [module]
        read = group(group_sensor_values)
        components = read if isinstance(module, list) else [read]
        assert isinstance(components, list)
        assert len(components) == len(reads)
        for component, module_read in zip(components, reads, strict=True):
            assert component is module_read(sensor_values)
    for group, module in links.parameters:
        assert not isinstance(module, list)
        assert group(group_parameters) == module(parameters)


PVT_SENSOR_VALUES = PvtSensorValues.initial()
PVT_PARAMETERS = PvtParameters(
    main_aft_minimum_pump_dutypoint=0.35,
    main_aft_mix_tuning=(-0.006, -0.001, 0.0),
    owners_mix_tuning=(-0.007, -0.001, 0.0),
    main_aft_pump_tuning=(-0.0006, -0.0001, -1e-05),
    owners_pump_tuning=(-0.0007, -0.0001, -1e-05),
)


@pytest.mark.parametrize(
    ("links", "group_sensor_values", "group_parameters"),
    [
        pytest.param(
            PvtControl.pvt_main_fwd_group,
            PVT_SENSOR_VALUES.pvt_main_fwd_group,
            main_pvt_group_parameters(PVT_PARAMETERS),
            id="main_fwd",
        ),
        pytest.param(
            PvtControl.pvt_main_aft_group,
            PVT_SENSOR_VALUES.pvt_main_aft_group,
            aft_pvt_group_parameters(PVT_PARAMETERS),
            id="main_aft",
        ),
        pytest.param(
            PvtControl.pvt_owners_group,
            PVT_SENSOR_VALUES.pvt_owners_group,
            owners_pvt_group_parameters(PVT_PARAMETERS),
            id="owners",
        ),
    ],
)
def test_a_pvt_groups_links_read_what_pvt_hands_it(
    links: PvtGroupLinks,
    group_sensor_values: PvtGroupSensorValues,
    group_parameters: PvtGroupParameters,
) -> None:
    _assert_agree(
        links, group_sensor_values, PVT_SENSOR_VALUES, group_parameters, PVT_PARAMETERS
    )


DC_SENSOR_VALUES = DcSensorValues.initial()
DC_PARAMETERS = DcParameters(
    brightloops_fwd_mix_tuning=(-0.02, -0.001, -0.01),
    ugrids_mix_tuning=(-0.03, -0.001, -0.01),
    brightloops_fwd_pump_tuning=(0.02, 0.001, 0),
    ugrids_pump_tuning=(0.03, 0.001, 0),
)


@pytest.mark.parametrize(
    ("links", "group_sensor_values", "group_parameters"),
    [
        pytest.param(
            DcControl.dc_brightloops_aft_group,
            DC_SENSOR_VALUES.dc_brightloops_aft_converters,
            brightloops_aft_parameters(DC_PARAMETERS),
            id="brightloops_aft",
        ),
        pytest.param(
            DcControl.dc_brightloops_fwd_group,
            DC_SENSOR_VALUES.dc_brightloops_fwd_converters,
            brightloops_fwd_parameters(DC_PARAMETERS),
            id="brightloops_fwd",
        ),
        pytest.param(
            DcControl.dc_ugrids_group,
            DC_SENSOR_VALUES.dc_ugrids_converters,
            ugrids_parameters(DC_PARAMETERS),
            id="ugrids",
        ),
    ],
)
def test_a_converter_groups_links_read_what_dc_hands_it(
    links: ConvertersLinks,
    group_sensor_values: ConvertersSensorValues,
    group_parameters: ConvertersParameters,
) -> None:
    _assert_agree(
        links, group_sensor_values, DC_SENSOR_VALUES, group_parameters, DC_PARAMETERS
    )

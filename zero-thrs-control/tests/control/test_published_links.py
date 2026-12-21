"""The Links each module's Controller state publishes for its controllers."""

from pydantic import BaseModel, JsonValue

from thrs.control.modules.adsorption.control import AdsorptionControllerState
from thrs.control.modules.consumers.control import ConsumersControllerState
from thrs.control.modules.dc.control import DcControllerState
from thrs.control.modules.dc.converters import ConvertersControllerState
from thrs.control.modules.dhw.control import DhwControllerState
from thrs.control.modules.drives.control import DrivesControllerState
from thrs.control.modules.pcm.control import PcmControllerState
from thrs.control.modules.pvt.control import PvtControllerState
from thrs.control.modules.pvt.group import PvtGroupControllerState
from thrs.control.modules.thrusters.control import ThrustersControllerState


def _published_links(state: type[BaseModel]) -> dict[str, JsonValue]:
    links: dict[str, JsonValue] = {}
    for name, field in state.model_fields.items():
        extra = field.json_schema_extra
        if isinstance(extra, dict) and "links" in extra:
            links[name] = extra["links"]
    return links


def test_drives_publishes_its_controllers_links() -> None:
    assert _published_links(DrivesControllerState) == {
        "drives_aft_flow_controller": {
            "actuator": "drives_flowcontrol_propdrive_aft.setpoint",
            "measurement": {
                "sum": [
                    "drives_flow_propdrive_aft1.flow",
                    "drives_flow_propdrive_aft2.flow",
                ]
            },
            "output_limits": ["flowcontrol_minimum_opening", 1.0],
            "target": ["propulsion_drives_flow_setpoint"],
            "tuning": "aft_flow_balance_tuning",
        },
        "drives_fwd_flow_controller": {
            "actuator": "drives_flowcontrol_propdrive_fwd.setpoint",
            "measurement": {
                "sum": [
                    "drives_flow_propdrive_fwd1.flow",
                    "drives_flow_propdrive_fwd2.flow",
                ]
            },
            "output_limits": ["flowcontrol_minimum_opening", 1.0],
            "target": ["propulsion_drives_flow_setpoint"],
            "tuning": "fwd_flow_balance_tuning",
        },
        "drives_heat_dump_controller": {
            "actuator": "drives_mix_exchanger.setpoint",
            "measurement": "drives_temperature_supply.temperature",
            "target": [
                "shorepower_maximum_supply_temperature",
                "propulsion_maximum_supply_temperature",
            ],
            "tuning": "heat_dump_tuning",
        },
        "drives_pump_controller_propulsion": {
            "actuator": ["drives_pump1.dutypoint", "drives_pump2.dutypoint"],
            "measurement": {"computed": "the sum of its branches' flows"},
            "output_limits": [
                ["shorepower_minimum_pump_dutypoint", "drives_minimum_pump_dutypoint"],
                1.0,
            ],
            "target": {"computed": "the sum of its branches' Targets"},
            "tuning": "pump_tuning",
        },
        "drives_pump_controller_shorepower": {
            "actuator": ["drives_pump1.dutypoint", "drives_pump2.dutypoint"],
            "measurement": "drives_flow_shorepower.flow",
            "output_limits": [
                ["shorepower_minimum_pump_dutypoint", "drives_minimum_pump_dutypoint"],
                1.0,
            ],
            "target": "shorepower_flow_setpoint",
            "tuning": "pump_tuning",
        },
        "drives_recovery_mix_controller": {
            "actuator": "drives_mix_recovery.setpoint",
            "measurement": "drives_temperature_recovery.temperature",
            "target": [
                "shorepower_recovery_temperature",
                "propulsion_recovery_temperature",
            ],
            "tuning": "recovery_mix_tuning",
        },
    }


def test_thrusters_publishes_its_controllers_links() -> None:
    assert _published_links(ThrustersControllerState) == {
        "thrusters_aft_flow_controller": {
            "actuator": "thrusters_flowcontrol_aft.setpoint",
            "measurement": "thrusters_flow_aft.flow",
            "output_limits": ["flowcontrol_minimum_opening", 1.0],
            "target": ["thrusters_minimum_flow", "cooling_flow"],
            "tuning": "aft_flow_balance_tuning",
        },
        "thrusters_aft_recovery_temperature_controller": {
            "actuator": {"controller": "thrusters_flowcontrol_aft.setpoint"},
            "measurement": "thrusters_temperature_aft.temperature",
            "output_limits": ["thrusters_minimum_flow", "thrusters_maximum_flow"],
            "target": "recovery_temperature",
            "tuning": "aft_temperature_tuning",
        },
        "thrusters_fwd_flow_controller": {
            "actuator": "thrusters_flowcontrol_fwd.setpoint",
            "measurement": "thrusters_flow_fwd.flow",
            "output_limits": ["flowcontrol_minimum_opening", 1.0],
            "target": ["thrusters_minimum_flow", "cooling_flow"],
            "tuning": "fwd_flow_balance_tuning",
        },
        "thrusters_fwd_recovery_temperature_controller": {
            "actuator": {"controller": "thrusters_flowcontrol_fwd.setpoint"},
            "measurement": "thrusters_temperature_fwd.temperature",
            "output_limits": ["thrusters_minimum_flow", "thrusters_maximum_flow"],
            "target": "recovery_temperature",
            "tuning": "fwd_temperature_tuning",
        },
        "thrusters_heat_dump_controller": {
            "actuator": "thrusters_mix_exchanger.setpoint",
            "measurement": "thrusters_temperature_supply.temperature",
            "target": ["maximum_supply_temperature", "cooling_temperature"],
            "tuning": "heat_dump_tuning",
        },
        "thrusters_pump_controller": {
            "actuator": ["thrusters_pump1.dutypoint", "thrusters_pump2.dutypoint"],
            "measurement": {"computed": "the sum of its branches' flows"},
            "target": {"computed": "the sum of its branches' Targets"},
            "tuning": "pump_tuning",
        },
        "thrusters_warmup_mix_controller": {
            "actuator": "thrusters_mix_recovery.setpoint",
            "measurement": "thrusters_temperature_recovery.temperature",
            "target": "warmup_temperature",
            "tuning": "warmup_mix_tuning",
        },
    }


def test_consumers_publishes_its_controllers_links() -> None:
    assert _published_links(ConsumersControllerState) == {
        "consumers_adsorption_flow_controller": {
            "actuator": "consumers_flowcontrol_adsorption.setpoint",
            "measurement": "consumers_flow_adsorption.flow",
            "target": {"ratio": "adsorption_flow_ratio_setpoint"},
            "tuning": "adsorption_flow_balance_tuning",
        },
        "consumers_bypass_flow_controller": {
            "actuator": "consumers_flowcontrol_bypass.setpoint",
            "measurement": "consumers_flow_bypass.flow",
            "target": {"computed": "the rest of the total flow"},
            "tuning": "bypass_flow_balance_tuning",
        },
        "consumers_dhw_flow_controller": {
            "actuator": "consumers_flowcontrol_dhw.setpoint",
            "measurement": "consumers_flow_dhw.flow",
            "target": {"ratio": "dhw_flow_ratio_setpoint"},
            "tuning": "dhw_flow_balance_tuning",
        },
    }


def test_pcm_publishes_its_controllers_links() -> None:
    assert _published_links(PcmControllerState) == {
        "pcm_module1_charge_controller": {
            "circuits": ["pcm_heat_module1", "pcm_heat_module1_freshwater"],
            "branch": {"controller": "pcm_flowcontrol_module1.setpoint"},
            "heating": "pcm_module1.on",
        },
        "pcm_module2_charge_controller": {
            "circuits": ["pcm_heat_module2"],
            "branch": {"controller": "pcm_flowcontrol_module2.setpoint"},
        },
        "pcm_module3_charge_controller": {
            "circuits": ["pcm_heat_module3"],
            "branch": {"controller": "pcm_flowcontrol_module3.setpoint"},
        },
        "pcm_module4_charge_controller": {
            "circuits": ["pcm_heat_module4"],
            "branch": {"controller": "pcm_flowcontrol_module4.setpoint"},
        },
        "pcm_module1_flow_controller": {
            "actuator": "pcm_flowcontrol_module1.setpoint",
            "measurement": "pcm_flow_module1.flow",
            "target": ["pcm_discharge_flow", "pcm_charge_flow"],
            "tuning": "module1_flow_tuning",
        },
        "pcm_module2_flow_controller": {
            "actuator": "pcm_flowcontrol_module2.setpoint",
            "measurement": "pcm_flow_module2.flow",
            "target": ["pcm_discharge_flow", "pcm_charge_flow"],
            "tuning": "module2_flow_tuning",
        },
        "pcm_module3_flow_controller": {
            "actuator": "pcm_flowcontrol_module3.setpoint",
            "measurement": "pcm_flow_module3.flow",
            "target": ["pcm_discharge_flow", "pcm_charge_flow"],
            "tuning": "module3_flow_tuning",
        },
        "pcm_module4_flow_controller": {
            "actuator": "pcm_flowcontrol_module4.setpoint",
            "measurement": "pcm_flow_module4.flow",
            "target": ["pcm_discharge_flow", "pcm_charge_flow"],
            "tuning": "module4_flow_tuning",
        },
        "pcm_pump_flow_controller": {
            "actuator": ["pcm_pump.dutypoint"],
            "measurement": {"computed": "the sum of its branches' flows"},
            "target": {"computed": "the sum of its branches' Targets"},
            "tuning": "pump_tuning",
        },
    }


def test_adsorption_publishes_its_controllers_links() -> None:
    assert _published_links(AdsorptionControllerState) == {
        "adsorption_hot_mix_controller": {
            "actuator": "adsorption_mix_hot.setpoint",
            "measurement": "adsorption_temperature_hot_supply.temperature",
            "target": "hot_supply_temperature_setpoint",
            "tuning": "hot_mix_tuning",
        },
        "adsorption_recovery_controller": {
            "actuator": "adsorption_flowcontrol_waste.setpoint",
            "measurement": "adsorption_chiller.temperature_waste_out",
            "target": "waste_recovery_temperature_setpoint",
            "tuning": "recovery_tuning",
        },
        "adsorption_waste_cooling_controller": {
            "actuator": "adsorption_mix_waste.setpoint",
            "measurement": "adsorption_chiller.temperature_waste_in",
            "target": "waste_cooling_temperature_setpoint",
            "tuning": "waste_cooling_tuning",
        },
    }


def test_pvt_groups_publish_their_controllers_links() -> None:
    assert _published_links(PvtGroupControllerState) == {
        "pvt_group_pump_controller": {
            "actuator": "pump.dutypoint",
            "measurement": "temperature_return.temperature",
            "output_limits": ["minimum_pump_dutypoint", 1.0],
            "target": "recovery_temperature",
            "tuning": "pump_tuning",
        },
        "pvt_group_warmup_mix_controller": {
            "actuator": "mix.setpoint",
            "measurement": "temperature_return.temperature",
            "target": "warmup_temperature",
            "tuning": "warmup_mix_tuning",
        },
    }


def test_pvt_publishes_its_controllers_links() -> None:
    assert _published_links(PvtControllerState) == {
        "pvt_heat_dump_controller": {
            "actuator": "pvt_mix_exchanger.setpoint",
            "measurement": "pvt_temperature_supply.temperature",
            "target": "maximum_supply_temperature",
            "tuning": "heat_dump_tuning",
        },
        "pvt_main_aft_pump_controller": {
            "actuator": "pvt_pump_main_aft.dutypoint",
            "measurement": "pvt_temperature_main_aft_return.temperature",
            "output_limits": ["main_aft_minimum_pump_dutypoint", 1.0],
            "target": "recovery_temperature",
            "tuning": "main_aft_pump_tuning",
        },
        "pvt_main_aft_warmup_mix_controller": {
            "actuator": "pvt_mix_main_aft.setpoint",
            "measurement": "pvt_temperature_main_aft_return.temperature",
            "target": "warmup_temperature",
            "tuning": "main_aft_mix_tuning",
        },
        "pvt_main_fwd_pump_controller": {
            "actuator": "pvt_pump_main_fwd.dutypoint",
            "measurement": "pvt_temperature_main_fwd_return.temperature",
            "output_limits": ["main_fwd_minimum_pump_dutypoint", 1.0],
            "target": "recovery_temperature",
            "tuning": "main_fwd_pump_tuning",
        },
        "pvt_main_fwd_warmup_mix_controller": {
            "actuator": "pvt_mix_main_fwd.setpoint",
            "measurement": "pvt_temperature_main_fwd_return.temperature",
            "target": "warmup_temperature",
            "tuning": "main_fwd_mix_tuning",
        },
        "pvt_owners_pump_controller": {
            "actuator": "pvt_pump_owners.dutypoint",
            "measurement": "pvt_temperature_owners_return.temperature",
            "output_limits": ["owners_minimum_pump_dutypoint", 1.0],
            "target": "recovery_temperature",
            "tuning": "owners_pump_tuning",
        },
        "pvt_owners_warmup_mix_controller": {
            "actuator": "pvt_mix_owners.setpoint",
            "measurement": "pvt_temperature_owners_return.temperature",
            "target": "warmup_temperature",
            "tuning": "owners_mix_tuning",
        },
    }


def test_dc_converters_publish_their_controllers_links() -> None:
    assert _published_links(ConvertersControllerState) == {
        "converters_pump_controller": {
            "actuator": "pump.dutypoint",
            "measurement": "total_flow.flow",
            "target": {"computed": "the converter flow setpoint for each open branch"},
            "tuning": "pump_tuning",
        },
        "converters_warmup_mix_controller": {
            "actuator": "mix.setpoint",
            "measurement": "max_return_temperature_active_components.temperature",
            "target": "converter_warmup_temperature",
            "tuning": "warmup_mix_tuning",
        },
    }


def test_dc_publishes_its_controllers_links() -> None:
    assert _published_links(DcControllerState) == {
        "dc_brightloops_aft_pump_controller": {
            "actuator": "dc_pump_aft.dutypoint",
            "measurement": {
                "sum": [
                    "dc_flow_aft1.flow",
                    "dc_flow_aft2.flow",
                    "dc_flow_aft3.flow",
                    "dc_flow_aft4.flow",
                ]
            },
            "target": {"computed": "the converter flow setpoint for each open branch"},
            "tuning": "brightloops_aft_pump_tuning",
        },
        "dc_brightloops_aft_warmup_mix_controller": {
            "actuator": "dc_mix_aft.setpoint",
            "measurement": [
                "dc_temperature_aft1_return.temperature",
                "dc_temperature_aft2_return.temperature",
                "dc_temperature_aft3_return.temperature",
                "dc_temperature_aft4_return.temperature",
            ],
            "target": "warmup_temperature",
            "tuning": "brightloops_aft_mix_tuning",
        },
        "dc_brightloops_fwd_pump_controller": {
            "actuator": "dc_pump_fwd.dutypoint",
            "measurement": {"sum": ["dc_flow_fwd1.flow", "dc_flow_fwd2.flow"]},
            "target": {"computed": "the converter flow setpoint for each open branch"},
            "tuning": "brightloops_fwd_pump_tuning",
        },
        "dc_brightloops_fwd_warmup_mix_controller": {
            "actuator": "dc_mix_fwd.setpoint",
            "measurement": [
                "dc_temperature_fwd1_return.temperature",
                "dc_temperature_fwd2_return.temperature",
            ],
            "target": "warmup_temperature",
            "tuning": "brightloops_fwd_mix_tuning",
        },
        "dc_heat_dump_controller": {
            "actuator": "dc_mix_exchanger.setpoint",
            "measurement": "dc_temperature_supply.temperature",
            "target": "maximum_supply_temperature",
            "tuning": "heat_dump_tuning",
        },
        "dc_recovery_mix_controller": {
            "actuator": "dc_mix_recovery.setpoint",
            "measurement": "dc_temperature_recovery.temperature",
            "target": "recovery_temperature",
            "tuning": "recovery_mix_tuning",
        },
        "dc_ugrids_pump_controller": {
            "actuator": "dc_pump_ugrid.dutypoint",
            "measurement": {"sum": ["dc_flow_ugrid1.flow", "dc_flow_ugrid2.flow"]},
            "target": {"computed": "the converter flow setpoint for each open branch"},
            "tuning": "ugrids_pump_tuning",
        },
        "dc_ugrids_warmup_mix_controller": {
            "actuator": "dc_mix_ugrid.setpoint",
            "measurement": [
                "dc_temperature_ugrid1_return.temperature",
                "dc_temperature_ugrid2_return.temperature",
            ],
            "target": "warmup_temperature",
            "tuning": "ugrids_mix_tuning",
        },
    }


def test_dhw_publishes_its_controllers_links() -> None:
    assert _published_links(DhwControllerState) == {
        "dhw_dc_flow_controller": {
            "actuator": "dhw_flowcontrol_dc.setpoint",
            "measurement": "dhw_temperature_dc_return.temperature",
            "output_limits": ["dc_flowcontrol_minimum_setpoint", 1.0],
            "target": "filling_temperature_setpoint",
            "tuning": "dc_flow_tuning",
        },
        "dhw_drives_flow_controller": {
            "actuator": "dhw_flowcontrol_drives.setpoint",
            "measurement": "dhw_temperature_drives_return.temperature",
            "output_limits": ["drives_flowcontrol_minimum_setpoint", 1.0],
            "target": "filling_temperature_setpoint",
            "tuning": "drives_flow_tuning",
        },
        "dhw_pump_flow_controller": {
            "actuator": "dhw_pump.dutypoint",
            "measurement": "dhw_flow_boosting.flow",
            "output_limits": ["minimum_pump_dutypoint", 1.0],
            "target": ["ht_boosting_flow_setpoint", "heatpump_flow_setpoint"],
            "tuning": "pump_flow_tuning",
        },
    }

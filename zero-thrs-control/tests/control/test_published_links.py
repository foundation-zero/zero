"""The Links each module's Controller state publishes for its controllers."""

from pydantic import BaseModel, JsonValue

from thrs.control.modules.drives.control import DrivesControllerState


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
            "target": {"computed": "the sum of its branches' Targets"},
            "tuning": "pump_tuning",
        },
        "drives_pump_controller_shorepower": {
            "actuator": ["drives_pump1.dutypoint", "drives_pump2.dutypoint"],
            "measurement": "drives_flow_shorepower.flow",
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

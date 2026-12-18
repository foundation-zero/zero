import re
from dataclasses import dataclass
from enum import StrEnum

import structlog
from more_itertools import partition

from .types import IOTopic

logger = structlog.stdlib.get_logger(__name__)


class ComponentType(StrEnum):
    VALVE = "valve"
    PUMP = "pump"
    TEMPERATURE = "temperature"
    FLOW = "flow"
    FLOW_ONLY = "flow_only"
    PRESSURE = "pressure"
    RH33 = "rh33"
    PYRANOMETER = "pyranometer"
    LEVEL_SWITCH = "level_switch"
    LEVEL_SENSOR = "level_sensor"
    AMCS_MODE = "amcs_mode"
    CALCULATED_FLOW = "calculated_flow"
    CALCULATED_TEMPERATURE = "calculated_temperature"
    HEAT_TRANSFER = "heat_transfer"
    PID_CONTROLLER = "pid_controller"
    TANK_CONTROLLER = "tank_controller"
    PCM_CHARGE_CONTROLLER = "pcm_charge_controller"
    AUTOMATION_MODE = "automation_mode"
    # Devices outside the managed systems, in the Spec only (extra_topics.py).
    DRIVE = "drive"
    PCS = "pcs"
    # The kinds of system 45, which its addresses name (COMPONENTS_BY_KIND).
    AC_400V_BREAKER = "ac_400v_breaker"
    AC_400V_BUS_TIE = "ac_400v_bus_tie"
    AC_400V_DISTRIBUTION_BOARD = "ac_400v_distribution_board"
    AC_400V_SYNCHRONISER = "ac_400v_synchroniser"
    AMCS_ACCELERATION_SENSOR = "amcs_acceleration_sensor"
    AMCS_ALARM_PANEL = "amcs_alarm_panel"
    AMCS_CABINET = "amcs_cabinet"
    AMCS_GENERAL = "amcs_general"
    AMCS_HELM_STATION = "amcs_helm_station"
    AMCS_PLC = "amcs_plc"
    AMCS_UMS_ENTRANCE_UNIT = "amcs_ums_entrance_unit"
    BATTERY_COMPARTMENT = "battery_compartment"
    BATTERY_GENERAL = "battery_general"
    BATTERY_PACK = "battery_pack"
    BURGLAR_DETECTION_DETECTOR = "burglar_detection_detector"
    BURGLAR_DETECTION_GENERAL = "burglar_detection_general"
    DC_24V_BATTERY = "dc_24v_battery"
    DC_24V_BATTERY_CHARGER = "dc_24v_battery_charger"
    DC_24V_BREAKER = "dc_24v_breaker"
    DC_24V_DISTRIBUTION_BOARD = "dc_24v_distribution_board"
    DC_24V_POWER_SUPPLY = "dc_24v_power_supply"
    DC_350V_BREAKER = "dc_350v_breaker"
    DC_350V_BUS_TIE = "dc_350v_bus_tie"
    DC_700V_BREAKER = "dc_700v_breaker"
    DC_700V_DC_DC_CONVERTER = "dc_700v_dc_dc_converter"
    DC_700V_DC_SWITCH = "dc_700v_dc_switch"
    SHORE_CONVERTER = "shore_converter"
    DC_700V_SWITCHBOARD = "dc_700v_switchboard"
    # The uGrid inverters.
    CONVERTER = "converter"
    DC_AC_LC_FILTER = "dc_ac_lc_filter"
    DC_AC_TRANSFORMER = "dc_ac_transformer"
    SOLAR_ISOLATION_MONITOR = "solar_isolation_monitor"
    # Kinds of several systems that publish the same payload.
    DC_DC_CONVERTER = "dc_dc_converter"
    ISOLATION_MONITOR = "isolation_monitor"


class ValveType(StrEnum):
    """A valve's kind, which its technical name carries (`dhw-mix-boosting`)."""

    MIX = "mix"
    SWITCH = "switch"
    FLOW_CONTROL = "flowcontrol"


_MIN_TOPIC_PARTS = 3
_MODULE_TOPIC_PARTS = 4
_MAIN_SYSTEM_CODE_LENGTH = 2

SYSTEMS = (
    "250000-fresh-water",
    "250000-tech-water",
    "340000-sewage",
    "380000-sea-water",
    "500000-thrs",
    "45-ac-400v",
    "45-amcs",
    "45-battery",
    "45-burglar-detection",
    "45-dc-24v",
    "45-dc-350v",
    "45-dc-700v",
    "45-dc-ac",
    "45-solar",
)
COMPONENTS = {
    "mix": ComponentType.VALVE,
    "switch": ComponentType.VALVE,
    "flowcontrol": ComponentType.VALVE,
    "pump": ComponentType.PUMP,
    "pump1": ComponentType.PUMP,
    "pump2": ComponentType.PUMP,
    "temperature": ComponentType.TEMPERATURE,
    "flow": ComponentType.FLOW,
    "pressure": ComponentType.PRESSURE,
    "power": ComponentType.RH33,
    "pyranometer": ComponentType.PYRANOMETER,
    "level-switch": ComponentType.LEVEL_SWITCH,
    "level": ComponentType.LEVEL_SENSOR,
    "mode": ComponentType.AMCS_MODE,
}
# A two-digit system's address names the kind (`45-<system>/<kind>/<instance>`), so its
# component type is looked up rather than guessed from the technical name.
COMPONENTS_BY_KIND = {
    ("ac-400v", "breaker"): ComponentType.AC_400V_BREAKER,
    ("ac-400v", "bus-tie"): ComponentType.AC_400V_BUS_TIE,
    ("ac-400v", "distribution-board"): ComponentType.AC_400V_DISTRIBUTION_BOARD,
    ("ac-400v", "synchroniser"): ComponentType.AC_400V_SYNCHRONISER,
    ("amcs", "acceleration-sensor"): ComponentType.AMCS_ACCELERATION_SENSOR,
    ("amcs", "alarm-panel"): ComponentType.AMCS_ALARM_PANEL,
    ("amcs", "cabinet"): ComponentType.AMCS_CABINET,
    ("amcs", "general"): ComponentType.AMCS_GENERAL,
    ("amcs", "helm-station"): ComponentType.AMCS_HELM_STATION,
    ("amcs", "plc"): ComponentType.AMCS_PLC,
    ("amcs", "ums-entrance-unit"): ComponentType.AMCS_UMS_ENTRANCE_UNIT,
    ("battery", "compartment"): ComponentType.BATTERY_COMPARTMENT,
    ("battery", "general"): ComponentType.BATTERY_GENERAL,
    ("battery", "pack"): ComponentType.BATTERY_PACK,
    ("burglar-detection", "detector"): ComponentType.BURGLAR_DETECTION_DETECTOR,
    ("burglar-detection", "general"): ComponentType.BURGLAR_DETECTION_GENERAL,
    ("dc-24v", "battery"): ComponentType.DC_24V_BATTERY,
    ("dc-24v", "battery-charger"): ComponentType.DC_24V_BATTERY_CHARGER,
    ("dc-24v", "breaker"): ComponentType.DC_24V_BREAKER,
    ("dc-24v", "distribution-board"): ComponentType.DC_24V_DISTRIBUTION_BOARD,
    ("dc-24v", "power-supply"): ComponentType.DC_24V_POWER_SUPPLY,
    ("dc-350v", "breaker"): ComponentType.DC_350V_BREAKER,
    ("dc-350v", "bus-tie"): ComponentType.DC_350V_BUS_TIE,
    ("dc-350v", "dc-dc-converter"): ComponentType.DC_DC_CONVERTER,
    ("dc-350v", "isolation-monitor"): ComponentType.ISOLATION_MONITOR,
    ("dc-350v", "temperature-sensor"): ComponentType.TEMPERATURE,
    ("dc-700v", "breaker"): ComponentType.DC_700V_BREAKER,
    ("dc-700v", "dc-dc-converter"): ComponentType.DC_700V_DC_DC_CONVERTER,
    ("dc-700v", "dc-switch"): ComponentType.DC_700V_DC_SWITCH,
    ("dc-700v", "isolation-monitor"): ComponentType.ISOLATION_MONITOR,
    ("dc-700v", "shore-converter"): ComponentType.SHORE_CONVERTER,
    ("dc-700v", "switchboard"): ComponentType.DC_700V_SWITCHBOARD,
    ("dc-700v", "temperature-sensor"): ComponentType.TEMPERATURE,
    ("dc-ac", "inverter"): ComponentType.CONVERTER,
    ("dc-ac", "lc-filter"): ComponentType.DC_AC_LC_FILTER,
    ("dc-ac", "transformer"): ComponentType.DC_AC_TRANSFORMER,
    ("solar", "dc-dc-converter"): ComponentType.DC_DC_CONVERTER,
    ("solar", "isolation-monitor"): ComponentType.SOLAR_ISOLATION_MONITOR,
}

# Sort component keys by length in descending order to match the longest key first
component_keys = sorted(COMPONENTS.keys(), key=len, reverse=True)
system_pattern = re.compile(r"(\d{6}|\d{2})-([^/]+)")
component_pattern = re.compile(r"^.*?-(.*)")


@dataclass
class ManagedTopic:
    system_name: str
    module_name: str
    technical_name: str
    component: ComponentType
    topic: IOTopic
    valve_type: ValveType | None = None


def component_type(component_key: str, topic: IOTopic) -> ComponentType:
    component = COMPONENTS[component_key]
    # The fresh water, tech water and sea water meters publish only a flow; the THRS
    # meters also a quantity and a temperature. All are named `<module>-flow-…`, so only
    # their fields tell them apart.
    fields = {field.name for field in topic.fields}
    if component == ComponentType.FLOW and fields == {"Flow"}:
        return ComponentType.FLOW_ONLY
    return component


def extract_parts(topic: IOTopic) -> ManagedTopic | str:
    # example topics
    # marpower/500000-thrs/thrusters/thrusters-switch-aft
    # marpower/500000-thrs/dhw/dhw-temperature-dc-return
    # marpower/500000-thrs/pcm/pcm-flow-module3
    # marpower/250000-fresh-water/hot/hot-flow-crew-cabin-sb-mid
    # marpower/45-battery/pack/05-41-1
    # marpower/45-amcs/general
    parts = topic.topic.split("/", maxsplit=_MODULE_TOPIC_PARTS - 1)
    if len(parts) < _MIN_TOPIC_PARTS:
        return "Not enough topic parts"
    if len(parts) == _MODULE_TOPIC_PARTS and "/" in parts[3]:
        return "Too many topic parts"
    match = system_pattern.match(parts[1])
    if not match:
        return "System part is not formatted correctly"

    code, system = match.groups()
    system_name = system.replace("-", "_")
    if len(code) == _MAIN_SYSTEM_CODE_LENGTH:
        kind = parts[2]
        component = COMPONENTS_BY_KIND.get((system, kind))
        if component is None:
            return "Component is not of known type"
        # A system's only device of a kind has no instance; it goes by its kind.
        return ManagedTopic(system_name, kind, parts[-1], component, topic)

    if len(parts) < _MODULE_TOPIC_PARTS:
        return "Not enough topic parts"
    module_name = parts[2]
    technical_name = parts[3]
    if technical_name == "mode":
        component_string = "mode"
        technical_name = f"{module_name}-mode"
    else:
        match = component_pattern.match(technical_name)
        if not match:
            return "Component is not formatted correctly"
        component_string = match.group(1)

    for component_key in component_keys:
        if component_string == component_key or component_string.startswith(
            component_key + "-"
        ):
            return ManagedTopic(
                system_name,
                module_name,
                technical_name,
                component_type(component_key, topic),
                topic,
                ValveType(component_key) if component_key in ValveType else None,
            )
    return "Component is not of known type"


def extract_managed_topics(
    topics: list[IOTopic],
) -> tuple[list[ManagedTopic], list[IOTopic], list[IOTopic]]:
    """Extract managed topics from the given list of topics."""
    other_topics, matched_topics = partition(
        lambda topic: topic.topic.startswith(
            tuple(f"marpower/{system}/" for system in SYSTEMS)
        ),
        topics,
    )
    parsed_topics = [(extract_parts(topic), topic) for topic in matched_topics]
    managed_topics = [
        parts for parts, _ in parsed_topics if isinstance(parts, ManagedTopic)
    ]
    invalid_topics = [
        (parts, topic)
        for parts, topic in parsed_topics
        if not isinstance(parts, ManagedTopic)
    ]

    for topic in invalid_topics:
        logger.warning("Invalid managed topic", topic=topic[1].topic, reason=topic[0])

    return (
        managed_topics,
        [topic for _, topic in invalid_topics],
        list(other_topics),
    )

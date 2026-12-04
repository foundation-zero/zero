"""Devices outside the managed systems that the Spec carries by hand.

The propulsion control system (PCS) publishes on `150000-propulsion/<device>`, an address without a
kind, which the managed systems can't read: its two drives per thruster, each thruster's control
system and the helm stations as each of them sees one. Each is named as the topic-structure
proposal names it (system, kind, instance), at the address it publishes on: the MQTT GraphQL API
follows the address. The fields are the ones thrs-control and the Conning display read.
"""

# TODO: drop this table once the IO list addresses the propulsion devices by kind, as it does
# system 45.

from .managed_topics import ComponentType, ManagedTopic
from .types import IOTopic, IOValue

FIELDS: dict[ComponentType, dict[str, str]] = {
    ComponentType.DRIVE: {
        "VpEnable": "BOOLEAN",
        # The IO list says INTEGER, but Power arrives as a decimal (`0.0`); REAL takes both.
        "TempPowerStage": "REAL",
        "Power": "REAL",
    },
    # The IO list gives no data types for these; the values arrive as decimals and booleans. The
    # names are the IO list's own, spelling included.
    ComponentType.PCS: {
        "PropellorAzimuth": "REAL",  # deg
        "PropellorPitch": "REAL",  # deg
        "AzimuthPropSpeed": "REAL",  # rpm
        "MotorTorque": "REAL",  # %
        "HydrTankTemp": "REAL",  # °C
        "TotalSoCAvailBatteries": "REAL",  # %
        "TotalEnergyAvailBatteries": "REAL",  # kWh
        "TotalPowerBatteries": "REAL",  # kW
        "TimeUtillFull": "REAL",  # min
        "TimeUntillEmpty": "REAL",  # min
    },
    ComponentType.PCS_HELM: {
        "StationSelected": "BOOLEAN",
        "PropModeSelectedThruster": "BOOLEAN",
        "ManModeSelectedThruster": "BOOLEAN",
        "RegModeSelectedThruster": "BOOLEAN",
    },
}


def propulsion_topic(
    kind: ComponentType, instance: str, yard_tag: str | None = None
) -> ManagedTopic:
    """A propulsion device, at `marpower/150000-propulsion/<instance>`."""
    fields = [
        IOValue(name, data_type, yard_tag) for name, data_type in FIELDS[kind].items()
    ]
    return ManagedTopic(
        system_name="propulsion",
        module_name=kind.replace("_", "-"),
        technical_name=instance,
        component=kind,
        topic=IOTopic(f"marpower/150000-propulsion/{instance}", fields),
    )


EXTRA_TOPICS = [
    # Only the drives have yard tags, the ones thrs-control gives them. The proposal's next pass
    # has no designations for them yet.
    propulsion_topic(ComponentType.DRIVE, "pcs-aft-ara1", yard_tag="45002079"),
    propulsion_topic(ComponentType.DRIVE, "pcs-aft-ara2", yard_tag="45002079"),
    propulsion_topic(ComponentType.DRIVE, "pcs-fwd-ara1", yard_tag="45002080"),
    propulsion_topic(ComponentType.DRIVE, "pcs-fwd-ara2", yard_tag="45002080"),
    propulsion_topic(ComponentType.PCS, "pcs-aft"),
    propulsion_topic(ComponentType.PCS, "pcs-fwd"),
    propulsion_topic(ComponentType.PCS_HELM, "pcs-aft-pshelm"),
    propulsion_topic(ComponentType.PCS_HELM, "pcs-aft-sbhelm"),
    propulsion_topic(ComponentType.PCS_HELM, "pcs-fwd-pshelm"),
    propulsion_topic(ComponentType.PCS_HELM, "pcs-fwd-sbhelm"),
]

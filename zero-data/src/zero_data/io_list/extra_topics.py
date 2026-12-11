"""Devices outside the managed systems that the Spec carries by hand.

The propulsion drives and the propulsion control system publish on `150000-propulsion/<device>`,
an address without a kind, which the managed systems can't read. Each is named as the topic-structure proposal names it (system, kind,
instance), at the address it publishes on: the MQTT GraphQL API follows the address. The fields are
the ones thrs-control reads.
"""

# TODO: drop this table once the IO list addresses the drives by kind, as it does system 45.

from .managed_topics import ComponentType, ManagedTopic
from .types import IOTopic, IOValue

FIELDS: dict[ComponentType, dict[str, str]] = {
    ComponentType.DRIVE: {
        "VpEnable": "BOOLEAN",
        # The IO list says INTEGER, but Power arrives as a decimal (`0.0`); REAL takes both.
        "TempPowerStage": "REAL",
        "Power": "REAL",
    },
    ComponentType.PCS: {
        # 0 Off, 1 Sailing, 2 Propulsion, 3 Maneuvering, 4 Regeneration.
        "PropellorSailingMode": "INTEGER",
    },
}


def extra_topic(
    *, address: str, system: str, kind: ComponentType, instance: str, yard_tag: str
) -> ManagedTopic:
    fields = [
        IOValue(name, data_type, yard_tag) for name, data_type in FIELDS[kind].items()
    ]
    return ManagedTopic(
        system_name=system,
        module_name=kind.replace("_", "-"),
        technical_name=instance,
        component=kind,
        topic=IOTopic(address, fields),
    )


# The yard tags are the ones thrs-control gives these devices.
EXTRA_TOPICS = [
    # The proposal's next pass has no designations for the drives yet.
    extra_topic(
        address="marpower/150000-propulsion/pcs-aft-ara1",
        system="propulsion",
        kind=ComponentType.DRIVE,
        instance="pcs-aft-ara1",
        yard_tag="45002079",
    ),
    extra_topic(
        address="marpower/150000-propulsion/pcs-aft-ara2",
        system="propulsion",
        kind=ComponentType.DRIVE,
        instance="pcs-aft-ara2",
        yard_tag="45002079",
    ),
    extra_topic(
        address="marpower/150000-propulsion/pcs-fwd-ara1",
        system="propulsion",
        kind=ComponentType.DRIVE,
        instance="pcs-fwd-ara1",
        yard_tag="45002080",
    ),
    extra_topic(
        address="marpower/150000-propulsion/pcs-fwd-ara2",
        system="propulsion",
        kind=ComponentType.DRIVE,
        instance="pcs-fwd-ara2",
        yard_tag="45002080",
    ),
    extra_topic(
        address="marpower/150000-propulsion/pcs-aft",
        system="propulsion",
        kind=ComponentType.PCS,
        instance="pcs-aft",
        yard_tag="15001001",
    ),
    extra_topic(
        address="marpower/150000-propulsion/pcs-fwd",
        system="propulsion",
        kind=ComponentType.PCS,
        instance="pcs-fwd",
        yard_tag="15001002",
    ),
]

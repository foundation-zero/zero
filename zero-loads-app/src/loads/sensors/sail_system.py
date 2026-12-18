from abc import ABC
from typing import Annotated, TypeAlias

from pydantic import BeforeValidator, Field

from .base import LoadsModel
from .units import (
    Alarm as BaseAlarm,
)
from .units import (
    Load as BaseLoad,
)
from .units import (
    Lock,
    ScalingMeta,
    VariableMeta,
    decakilogram_to_tonne,
    per_mille_to_ratio,
    ratio_to_per_mille,
    tonne_to_decakilogram,
)
from .units import (
    MaxLoad as BaseMaxLoad,
)
from .units import (
    MaxPosition as BaseMaxPosition,
)
from .units import (
    MinPosition as BaseMinPosition,
)
from .units import (
    Position as BasePosition,
)
from .units import (
    RelativePosition as BaseRelativePosition,
)

Load: TypeAlias = Annotated[  # Needed to be able to override Field constraints where needed (e.g. in Vang). Pydantic has no fixed order to resolve nested `Field`s in inside of `Annotated`s
    BaseLoad,
    Field(validation_alias="st_Load/i_Load"),
    BeforeValidator(decakilogram_to_tonne),
    ScalingMeta(
        conversion=decakilogram_to_tonne,
        inverse_conversion=tonne_to_decakilogram,
    ),
    VariableMeta(name="load"),
]

MaxLoad: TypeAlias = Annotated[
    BaseMaxLoad,
    Field(validation_alias="st_Load/i_MaxLoadSetting"),
    BeforeValidator(decakilogram_to_tonne),
    ScalingMeta(
        conversion=decakilogram_to_tonne,
        inverse_conversion=tonne_to_decakilogram,
    ),
    VariableMeta(threshold_for="load_alarm"),
]

LoadFailure: TypeAlias = Annotated[
    BaseAlarm,
    Field(validation_alias="st_Load/x_Failure"),
    VariableMeta(
        unit="bool", name="load_sensor_failure", type="alarm", alarm_for="load"
    ),
]

LoadAlarm: TypeAlias = Annotated[
    BaseAlarm,
    Field(validation_alias="st_Load/x_MaxLimitReached"),
    VariableMeta(unit="bool", name="max_load_alarm", type="alarm", alarm_for="load"),
]

BlockLoad: TypeAlias = Annotated[Load, Field(validation_alias="i_blockLoad")]

# The block load is twice the line load, as is its setting, so the line load alarm
# (st_Load/x_MaxLimitReached) fires at the block load setting.
MaxBlockLoad: TypeAlias = Annotated[
    MaxLoad, Field(validation_alias="i_MaxBlockLoadSetting")
]

LoadPinLoad: TypeAlias = Annotated[Load, Field(validation_alias="st_LoadLc/i_Load")]

LoadPinMaxLoad: TypeAlias = Annotated[
    MaxLoad, Field(validation_alias="st_LoadLc/i_MaxLoadSetting")
]

LoadPinLoadFailure: TypeAlias = Annotated[
    LoadFailure, Field(validation_alias="st_LoadLc/x_Failure")
]

LoadPinLoadAlarm: TypeAlias = Annotated[
    LoadAlarm, Field(validation_alias="st_LoadLc/x_MaxLimitReached")
]

RelativePosition: TypeAlias = Annotated[
    BaseRelativePosition,
    Field(validation_alias="st_position/i_Position_permille"),
    VariableMeta(name="relative-position"),
    BeforeValidator(per_mille_to_ratio),
    ScalingMeta(
        conversion=per_mille_to_ratio,
        inverse_conversion=ratio_to_per_mille,
    ),
]

Position: TypeAlias = Annotated[
    BasePosition,
    Field(validation_alias="st_position/i_Position_mm"),
    VariableMeta(name="position"),
]

PositionFailure: TypeAlias = Annotated[
    BaseAlarm,
    Field(validation_alias="st_position/x_Failure"),
    VariableMeta(
        unit="bool",
        name="position_sensor_failure",
        type="alarm",
        alarm_for="relative_position",
    ),
]

MaxPositionAlarm: TypeAlias = Annotated[
    BaseAlarm,
    Field(validation_alias="st_position/x_MaxLimitReached"),
    VariableMeta(
        name="max-position-alarm",
        type="alarm",
        alarm_for="relative_position",
        value_from="position",
    ),
]

MinPositionAlarm: TypeAlias = Annotated[
    BaseAlarm,
    Field(validation_alias="st_position/x_MinLimitReached"),
    VariableMeta(
        name="min-position-alarm",
        type="alarm",
        alarm_for="relative_position",
        value_from="position",
    ),
]

MaxPosition: TypeAlias = Annotated[
    BaseMaxPosition,
    Field(validation_alias="st_position/i_MaxPosition"),
    VariableMeta(threshold_for="max_position_alarm"),
]

MinPosition: TypeAlias = Annotated[
    BaseMinPosition,
    Field(validation_alias="st_position/i_MinPosition"),
    VariableMeta(threshold_for="min_position_alarm"),
]


class PrimaryWinchPs(LoadsModel, ABC):
    TOPIC = "sail-systems/fe212-primary-deck-winch-ps"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Primary PT",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad


class PrimaryWinchSb(LoadsModel, ABC):
    TOPIC = "sail-systems/fe308-primary-deck-winch-sb"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Primary SB",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad


class AftWinchPs(LoadsModel, ABC):
    TOPIC = "sail-systems/fe408-aft-deck-deck-winch-ps"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Aft Winch PT",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad


class AftWinchSb(LoadsModel, ABC):
    TOPIC = "sail-systems/fe508-aft-deck-deck-winch-sb"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Aft Winch SB",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad


class BladeAdjuster(LoadsModel, ABC):
    TOPIC = "sail-systems/f0103-blade-adjuster"
    load: Annotated[Load, VariableMeta(display_name="RTA")]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    # The PLC adds the blade cunningham load to the adjuster load.
    headstay_combined_load: Annotated[
        Load,
        Field(validation_alias="i_CombinedLoad"),
        VariableMeta(
            name="headstay_combined_load",
            display_name="Headstay Comb",
            technical_name="main-headstay-combined-load",
        ),
    ]
    headstay_combined_load_alarm: Annotated[
        LoadAlarm,
        Field(validation_alias="x_CombinedLoadAlarm"),
        VariableMeta(
            name="headstay_combined_max_load_alarm",
            alarm_for="headstay_combined_load",
        ),
    ]
    headstay_combined_max_load: Annotated[
        MaxLoad,
        Field(validation_alias="i_MaxCombinedLoadSetting"),
        VariableMeta(threshold_for="headstay_combined_load_alarm"),
    ]
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            display_name="RTA",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class BladeCunningham(LoadsModel, ABC):
    TOPIC = "sail-systems/f0101-blade-cunningham"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Cunningham",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    relative_position: Annotated[
        RelativePosition,
        Field(validation_alias="i_PositionAvg_permille"),
        VariableMeta(
            display_name="Cunningham",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    position_ps_failure: Annotated[
        PositionFailure,
        Field(validation_alias="st_positionPs/x_Failure"),
        VariableMeta(
            name="position-ps-sensor-failure",
            display_name="Blade Cunningham PT Position Failure",
        ),
    ]
    position_sb_failure: Annotated[
        PositionFailure,
        Field(validation_alias="st_positionSb/x_Failure"),
        VariableMeta(
            name="position-sb-sensor-failure",
            display_name="Blade Cunningham SB Position Failure",
        ),
    ]


class BladeSheetFeederPs(LoadsModel, ABC):
    TOPIC = "sail-systems/fe202-blade-sheet-ps-feeder"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Sheet PT",
            technical_name="blade-sheet-ps-load",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad


class BladeSheetFeederSb(LoadsModel, ABC):
    TOPIC = "sail-systems/fe302-blade-sheet-sb-feeder"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Sheet SB",
            technical_name="blade-sheet-sb-load",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad


class BladeTweakerPs(LoadsModel, ABC):
    TOPIC = "sail-systems/f0206-blade-tweaker-ps"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Tweaker PT",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            display_name="Tweaker PT",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class BladeTweakerSb(LoadsModel, ABC):
    TOPIC = "sail-systems/f0207-blade-tweaker-sb"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Tweaker SB",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            display_name="Tweaker SB",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class CodeZeroTack(LoadsModel, ABC):
    TOPIC = "sail-systems/f0102-code-sail-tack"
    load: Annotated[
        Load,
        VariableMeta(display_name="Tack"),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    relative_position: Annotated[
        RelativePosition,
        Field(validation_alias="i_PositionAvg_permille"),
        VariableMeta(
            display_name="Tack",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    position_ps_failure: Annotated[
        PositionFailure,
        Field(validation_alias="st_positionPs/x_Failure"),
        VariableMeta(
            name="position-ps-sensor-failure",
            display_name="Code Zero Tack PT Position Failure",
        ),
    ]
    position_sb_failure: Annotated[
        PositionFailure,
        Field(validation_alias="st_positionSb/x_Failure"),
        VariableMeta(
            name="position-sb-sensor-failure",
            display_name="Code Zero Tack SB Position Failure",
        ),
    ]


class A2Tack(LoadsModel, ABC):
    TOPIC = "sail-systems/a2-tack-placeholder"
    load: Annotated[Load, VariableMeta(display_name="Tack")]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad


class Mast(LoadsModel, ABC):
    TOPIC = "sail-systems/mast"
    lock_a2: Annotated[
        Lock,
        Field(validation_alias="ix_SnsrA2Lck"),
        VariableMeta(name="lock_a2", display_name="A2"),
    ]
    overhoist_a2: Annotated[
        Lock,
        Field(validation_alias="ix_SnsrA2LckOvrhst"),
        VariableMeta(name="overhoist_a2", display_name="A2"),
    ]
    lock_a3c0: Annotated[
        Lock,
        Field(validation_alias="ix_SnsrA3C0Lck"),
        VariableMeta(name="lock_a3c0", display_name="A3/C0"),
    ]
    overhoist_a3c0: Annotated[
        Lock,
        Field(validation_alias="ix_SnsrA3C0LckOvrhst"),
        VariableMeta(name="overhoist_a3c0", display_name="A3/C0"),
    ]
    lock_staysail: Annotated[
        Lock,
        Field(validation_alias="ix_SnsrStyslLck"),
        VariableMeta(name="lock_staysail", display_name="Staysail"),
    ]
    overhoist_staysail: Annotated[
        Lock,
        Field(validation_alias="ix_SnsrStyslLckOvrhst"),
        VariableMeta(name="overhoist_staysail", display_name="Staysail"),
    ]
    lock_trysail: Annotated[
        Lock,
        Field(validation_alias="ix_TrysailLck"),
        VariableMeta(name="lock_trysail", display_name="Trysail"),
    ]
    overhoist_trysail: Annotated[
        Lock,
        Field(validation_alias="ix_TrysailOvrhst"),
        VariableMeta(name="overhoist_trysail", display_name="Trysail"),
    ]
    lock_storm_jib: Annotated[
        Lock,
        Field(validation_alias="ix_StormJibLck"),
        VariableMeta(name="lock_storm_jib", display_name="Stormjib"),
    ]
    overhoist_storm_jib: Annotated[
        Lock,
        Field(validation_alias="ix_StormJibOvrhst"),
        VariableMeta(name="overhoist_storm_jib", display_name="Stormjib"),
    ]

    lock_mizzen_headsail: Annotated[
        Lock,
        Field(validation_alias="F0401_MzznHdFrlr/ix_SnsrHdslLck"),
        VariableMeta(name="lock_mizzen_headsail", display_name="Mizzen Headsail"),
    ]
    overhoist_mizzen_headsail: Annotated[
        Lock,
        Field(validation_alias="F0401_MzznHdFrlr/ix_SnsrHdslLckOvrhst"),
        VariableMeta(name="overhoist_mizzen_headsail", display_name="Mizzen Headsail"),
    ]

    lock_main_1: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrHlyrdLck1"),
        VariableMeta(name="lock_main_1", display_name="Reef 1"),
    ]
    lock_main_2: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrHlyrdLck2"),
        VariableMeta(name="lock_main_2", display_name="Reef 2"),
    ]
    lock_main_3: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrHlyrdLck3"),
        VariableMeta(name="lock_main_3", display_name="Reef 3"),
    ]
    lock_main_headboard: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrHlyrdLckFh"),
        VariableMeta(name="lock_main_headboard", display_name="Headboard"),
    ]
    overhoist_main_1: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrHlyrdLck1Ovrhst"),
        VariableMeta(name="overhoist_main_1", display_name="Reef 1"),
    ]
    overhoist_main_2: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrHlyrdLck2Ovrhst"),
        VariableMeta(name="overhoist_main_2", display_name="Reef 2"),
    ]
    overhoist_main_3: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrHlyrdLck3Ovrhst"),
        VariableMeta(name="overhoist_main_3", display_name="Reef 3"),
    ]
    overhoist_main_headboard: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrHlyrdLckFhOvrhst"),
        VariableMeta(name="overhoist_main_headboard", display_name="Headboard"),
    ]
    lock_main_boom_1: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrBmRfLck1"),
        VariableMeta(name="lock_main_boom_1", display_name="Boom Reef 1"),
    ]
    lock_main_boom_2: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrBmRfLck2"),
        VariableMeta(name="lock_main_boom_2", display_name="Boom Reef 2"),
    ]
    lock_main_boom_3: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrBmRfLck3"),
        VariableMeta(name="lock_main_boom_3", display_name="Boom Reef 3"),
    ]
    overhoist_main_boom_1: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrBmRfLck1Ovrhst"),
        VariableMeta(name="overhoist_main_boom_1", display_name="Boom Reef 1"),
    ]
    overhoist_main_boom_2: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrBmRfLck2Ovrhst"),
        VariableMeta(name="overhoist_main_boom_2", display_name="Boom Reef 2"),
    ]
    overhoist_main_boom_3: Annotated[
        Lock,
        Field(validation_alias="FE207_MnHlyrd/ix_SnsrBmRfLck3Ovrhst"),
        VariableMeta(name="overhoist_main_boom_3", display_name="Boom Reef 3"),
    ]

    lock_mizzen_1: Annotated[
        Lock,
        Field(validation_alias="FE404_MzznHlyrd/ix_SnsrHlyrdLck1"),
        VariableMeta(name="lock_mizzen_1", display_name="Reef 1"),
    ]
    lock_mizzen_2: Annotated[
        Lock,
        Field(validation_alias="FE404_MzznHlyrd/ix_SnsrHlyrdLck2"),
        VariableMeta(name="lock_mizzen_2", display_name="Reef 2"),
    ]
    lock_mizzen_headboard: Annotated[
        Lock,
        Field(validation_alias="FE404_MzznHlyrd/ix_SnsrHlyrdLckFh"),
        VariableMeta(name="lock_mizzen_headboard", display_name="Headboard"),
    ]
    overhoist_mizzen_1: Annotated[
        Lock,
        Field(validation_alias="FE404_MzznHlyrd/ix_SnsrHlyrdLck1Ovrhst"),
        VariableMeta(name="overhoist_mizzen_1", display_name="Reef 1"),
    ]
    overhoist_mizzen_2: Annotated[
        Lock,
        Field(validation_alias="FE404_MzznHlyrd/ix_SnsrHlyrdLck2Ovrhst"),
        VariableMeta(name="overhoist_mizzen_2", display_name="Reef 2"),
    ]
    overhoist_mizzen_headboard: Annotated[
        Lock,
        Field(validation_alias="FE404_MzznHlyrd/ix_SnsrHlyrdLckFhOvrhst"),
        VariableMeta(name="overhoist_mizzen_headboard", display_name="Headboard"),
    ]
    lock_mizzen_boom_1: Annotated[
        Lock,
        Field(validation_alias="FE404_MzznHlyrd/ix_SnsrBmRfLck1"),
        VariableMeta(name="lock_mizzen_boom_1", display_name="Boom Reef 1"),
    ]
    lock_mizzen_boom_2: Annotated[
        Lock,
        Field(validation_alias="FE404_MzznHlyrd/ix_SnsrBmRfLck2"),
        VariableMeta(name="lock_mizzen_boom_2", display_name="Boom Reef 2"),
    ]
    overhoist_mizzen_boom_1: Annotated[
        Lock,
        Field(validation_alias="FE404_MzznHlyrd/ix_SnsrBmRfLck1Ovrhst"),
        VariableMeta(name="overhoist_mizzen_boom_1", display_name="Boom Reef 1"),
    ]
    overhoist_mizzen_boom_2: Annotated[
        Lock,
        Field(validation_alias="FE404_MzznHlyrd/ix_SnsrBmRfLck2Ovrhst"),
        VariableMeta(name="overhoist_mizzen_boom_2", display_name="Boom Reef 2"),
    ]

    storm_jib_load: Annotated[
        Load,
        Field(validation_alias="StormSailFurlerLoad/i_Load"),
        VariableMeta(
            name="storm_jib_load",
            display_name="Tack",
            technical_name="storm-jib-tack-load",
        ),
    ]
    storm_jib_load_failure: Annotated[
        LoadFailure,
        Field(validation_alias="StormSailFurlerLoad/x_Failure"),
        VariableMeta(display_name="Tack Load Failure", alarm_for="storm_jib_load"),
    ]
    storm_jib_load_alarm: Annotated[
        LoadAlarm,
        Field(validation_alias="StormSailFurlerLoad/x_MaxLimitReached"),
        VariableMeta(alarm_for="storm_jib_load"),
    ]
    storm_jib_max_load: Annotated[
        MaxLoad,
        Field(validation_alias="StormSailFurlerLoad/i_MaxLoadSetting"),
        VariableMeta(threshold_for="storm_jib_load_alarm"),
    ]

    main_compression: Annotated[
        Load,
        Field(validation_alias="MainMastLoadShim/i_Load"),
        VariableMeta(
            name="main_compression",
            display_name="Compression",
            technical_name="main-mast-compression-load",
        ),
    ]
    main_compression_failure: Annotated[
        LoadFailure,
        Field(validation_alias="MainMastLoadShim/x_Failure"),
        VariableMeta(
            name="main_compression_sensor_failure",
            display_name="Main Mast Compression Load Failure",
            alarm_for="main_compression",
        ),
    ]
    main_compression_alarm: Annotated[
        LoadAlarm,
        Field(validation_alias="MainMastLoadShim/x_MaxLimitReached"),
        VariableMeta(
            name="main_compression_max_load_alarm", alarm_for="main_compression"
        ),
    ]
    main_compression_max_load: Annotated[
        MaxLoad,
        Field(validation_alias="MainMastLoadShim/i_MaxLoadSetting"),
        VariableMeta(threshold_for="main_compression_alarm"),
    ]
    mizzen_compression: Annotated[
        Load,
        Field(validation_alias="MzznMastLoadShim/i_Load"),
        VariableMeta(
            name="mizzen_compression",
            display_name="Compression",
            technical_name="mizzen-mast-compression-load",
        ),
    ]
    mizzen_compression_failure: Annotated[
        LoadFailure,
        Field(validation_alias="MzznMastLoadShim/x_Failure"),
        VariableMeta(
            name="mizzen_compression_sensor_failure",
            display_name="Mizzen Mast Compression Load Failure",
            alarm_for="mizzen_compression",
        ),
    ]
    mizzen_compression_alarm: Annotated[
        LoadAlarm,
        Field(validation_alias="MzznMastLoadShim/x_MaxLimitReached"),
        VariableMeta(
            name="mizzen_compression_max_load_alarm", alarm_for="mizzen_compression"
        ),
    ]
    mizzen_compression_max_load: Annotated[
        MaxLoad,
        Field(validation_alias="MzznMastLoadShim/i_MaxLoadSetting"),
        VariableMeta(threshold_for="mizzen_compression_alarm"),
    ]


class MainCheckstay(LoadsModel, ABC):
    TOPIC = "sail-systems/f0203-main-checkstay-deflector"
    deflector_relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            name="deflector-relative-position",
            display_name="Deflector",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    deflector_position: Annotated[Position, VariableMeta(name="deflector-position")]
    deflector_position_failure: Annotated[
        PositionFailure,
        VariableMeta(
            name="deflector-position-sensor-failure",
            alarm_for="deflector_relative_position",
        ),
    ]
    deflector_max_position_alarm: Annotated[
        MaxPositionAlarm,
        VariableMeta(
            name="deflector-max-position-alarm",
            alarm_for="deflector_relative_position",
            value_from="deflector_position",
        ),
    ]
    deflector_min_position_alarm: Annotated[
        MinPositionAlarm,
        VariableMeta(
            name="deflector-min-position-alarm",
            alarm_for="deflector_relative_position",
            value_from="deflector_position",
        ),
    ]
    deflector_max_position: Annotated[
        MaxPosition,
        VariableMeta(threshold_for="deflector_max_position_alarm"),
    ]
    deflector_min_position: Annotated[
        MinPosition,
        VariableMeta(threshold_for="deflector_min_position_alarm"),
    ]
    deflector_load: Annotated[
        Load,
        Field(validation_alias="i_Load"),
        VariableMeta(name="deflector-load", display_name="Deflector"),
    ]
    deflector_load_failure: Annotated[
        LoadFailure,
        VariableMeta(
            name="deflector-load-failure",
            display_name="Main Deflector Load Failure",
            alarm_for="deflector_load",
        ),
    ]
    deflector_load_alarm: Annotated[
        LoadAlarm,
        VariableMeta(
            name="deflector-load-alarm",
            display_name="Main Deflector Load Alarm",
            alarm_for="deflector_load",
        ),
    ]
    deflector_max_load: Annotated[
        MaxLoad,
        VariableMeta(
            name="deflector-max-load",
            display_name="Main Deflector Max Load",
            threshold_for="deflector_load_alarm",
        ),
    ]

    load_ps: Annotated[
        Load,
        Field(validation_alias="st_LoadPs/i_Load"),
        VariableMeta(
            name="ps-load",
            display_name="Checkstay PT",
        ),
    ]
    load_ps_failure: Annotated[
        LoadFailure,
        Field(validation_alias="st_LoadPs/x_Failure"),
        VariableMeta(
            name="ps-load-failure",
            display_name="Main Checkstay PT Load Failure",
            alarm_for="ps_load",
        ),
    ]
    load_sb_failure: Annotated[
        LoadFailure,
        Field(validation_alias="st_LoadSb/x_Failure"),
        VariableMeta(
            name="sb-load-failure",
            display_name="Main Checkstay SB Load Failure",
            alarm_for="sb_load",
        ),
    ]
    max_load_ps: Annotated[
        MaxLoad,
        Field(validation_alias="st_LoadPs/i_MaxLoadSetting"),
        VariableMeta(
            name="max-ps-load",
            display_name="Main Checkstay PT Max Load",
            threshold_for="load_ps_alarm",
        ),
    ]
    load_ps_alarm: Annotated[
        LoadAlarm,
        Field(validation_alias="st_LoadPs/x_MaxLimitReached"),
        VariableMeta(
            name="ps-load-alarm",
            display_name="Main Checkstay PT Load Alarm",
            alarm_for="ps_load",
        ),
    ]
    load_sb: Annotated[
        Load,
        Field(validation_alias="st_LoadSb/i_Load"),
        VariableMeta(
            name="sb-load",
            display_name="Checkstay SB",
        ),
    ]
    max_load_sb: Annotated[
        MaxLoad,
        Field(validation_alias="st_LoadSb/i_MaxLoadSetting"),
        VariableMeta(
            name="max-sb-load",
            display_name="Main Checkstay SB Max Load",
            threshold_for="load_sb_alarm",
        ),
    ]
    load_sb_alarm: Annotated[
        LoadAlarm,
        Field(validation_alias="st_LoadSb/x_MaxLimitReached"),
        VariableMeta(
            name="sb-load-alarm",
            display_name="Main Checkstay SB Load Alarm",
            alarm_for="sb_load",
        ),
    ]


class MainCunningham(LoadsModel, ABC):
    TOPIC = "sail-systems/f0205-main-cunningham"
    load: Annotated[
        Load,
        VariableMeta(display_name="Cunningham"),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            display_name="Cunningham",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class MainHalyard(LoadsModel, ABC):
    TOPIC = "sail-systems/fe207-main-halyard-captive-winch"
    load: Annotated[
        Load,
        VariableMeta(display_name="Halyard"),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad


class MainOuthaul(LoadsModel, ABC):
    TOPIC = "sail-systems/f0201-main-outhaul"
    # TODO: Read the load pin in the boom (st_LoadLc) once the PLC publishes it, as the IO list does.
    load: Annotated[
        Load,
        VariableMeta(display_name="Outhaul"),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            display_name="Outhaul", scale_min_label="out", scale_max_label="in"
        ),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class MainPreventer(LoadsModel, ABC):
    TOPIC = "sail-systems/f0204-main-boom-preventer"
    load: Annotated[
        LoadPinLoad,
        VariableMeta(display_name="Preventer"),
    ]
    load_failure: LoadPinLoadFailure
    load_alarm: LoadPinLoadAlarm
    max_load: LoadPinMaxLoad
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            display_name="Preventer",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class MainRunnerPs(LoadsModel, ABC):
    TOPIC = "sail-systems/fe401-main-runner-captive-winch-ps"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Runner Tail PT",
            technical_name="main-runner-tail-ps-load",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    stay_load: Annotated[
        Load,
        Field(validation_alias="i_stayLoad"),
        VariableMeta(
            name="stay_load",
            display_name="Runner Stay PT",
            technical_name="main-runner-stay-ps-load",
        ),
    ]
    block_load: Annotated[
        Load,
        Field(validation_alias="i_blockLoad"),
        VariableMeta(
            name="block_load",
            display_name="Runner Block PT",
            technical_name="main-runner-block-ps-load",
        ),
    ]


class MainRunnerSb(LoadsModel, ABC):
    TOPIC = "sail-systems/fe501-main-runner-captive-winch-sb"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Runner Tail SB",
            technical_name="main-runner-tail-sb-load",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    stay_load: Annotated[
        Load,
        Field(validation_alias="i_stayLoad"),
        VariableMeta(
            name="stay_load",
            display_name="Runner Stay SB",
            technical_name="main-runner-stay-sb-load",
        ),
    ]
    block_load: Annotated[
        Load,
        Field(validation_alias="i_blockLoad"),
        VariableMeta(
            name="block_load",
            display_name="Runner Block SB",
            technical_name="main-runner-block-sb-load",
        ),
    ]


class MainSheet(LoadsModel, ABC):
    TOPIC = "sail-systems/fe205-main-sheet-captive-winch"
    load: Annotated[BlockLoad, VariableMeta(display_name="Sheet")]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxBlockLoad


class MainVang(LoadsModel, ABC):
    TOPIC = "sail-systems/f0202-main-vang"
    load: Annotated[
        Load,
        Field(
            validation_alias="i_Load"
        ),  # Top-level i_Load assumed to be the effective load. st_LoadLc/i_Load is an alternative. Threshold (MaxLoadSetting) not exposed on this topic for ox_LoadAlarm — left open pending clarification.
        VariableMeta(
            display_name="Vang",
            scale_min_label="push",
            scale_max_label="pull",
        ),
    ]
    load_alarm: Annotated[
        LoadAlarm,
        Field(validation_alias="ox_LoadAlarm"),
    ]
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(display_name="Vang", scale_min_label="out", scale_max_label="in"),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class MainTraveller(LoadsModel, ABC):
    TOPIC = "sail-systems/fe405-main-sheet-traveller-winch"
    relative_position: Annotated[
        RelativePosition,
        Field(
            validation_alias="i_PositionPermille"
        ),  # No underscore, no st_position prefix — inconsistent with st_position/i_Position_permille used elsewhere
        VariableMeta(
            display_name="Traveller",
            scale_min_label="ps",
            scale_max_label="sb",
        ),
    ]
    inner_limit_alarm: Annotated[
        BaseAlarm,
        Field(validation_alias="xInnerLimit"),
        VariableMeta(
            name="inner-limit-alarm",
            display_name="Traveller Inner Limit Alarm",
            alarm_for="relative_position",
        ),
    ]
    outer_limit_alarm: Annotated[
        BaseAlarm,
        Field(validation_alias="xOuterLimit"),
        VariableMeta(
            name="outer-limit-alarm",
            display_name="Traveller Outer Limit Alarm",
            alarm_for="relative_position",
        ),
    ]


class MizzenCheckstay(LoadsModel, ABC):
    TOPIC = "sail-systems/f0503-mizzen-checkstay-deflector"
    deflector_relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            name="deflector-relative-position",
            display_name="Deflector",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    deflector_position: Annotated[Position, VariableMeta(name="deflector-position")]
    deflector_position_failure: Annotated[
        PositionFailure,
        VariableMeta(
            name="deflector-position-sensor-failure",
            alarm_for="deflector_relative_position",
        ),
    ]
    deflector_max_position_alarm: Annotated[
        MaxPositionAlarm,
        Field(validation_alias="st_position/x_MaxLimitReached"),
        VariableMeta(
            name="deflector-max-position-alarm",
            display_name="Mizzen Deflector Max Position Alarm",
            alarm_for="deflector_relative_position",
            value_from="deflector_position",
        ),
    ]
    deflector_min_position_alarm: Annotated[
        MinPositionAlarm,
        Field(validation_alias="st_position/x_MinLimitReached"),
        VariableMeta(
            name="deflector-min-position-alarm",
            display_name="Mizzen Deflector Min Position Alarm",
            alarm_for="deflector_relative_position",
            value_from="deflector_position",
        ),
    ]
    deflector_max_position: Annotated[
        MaxPosition,
        VariableMeta(threshold_for="deflector_max_position_alarm"),
    ]
    deflector_min_position: Annotated[
        MinPosition,
        VariableMeta(threshold_for="deflector_min_position_alarm"),
    ]

    deflector_load: Annotated[
        Load,
        Field(validation_alias="i_Load"),
        VariableMeta(name="deflector-load", display_name="Deflector"),
    ]
    deflector_load_failure: Annotated[
        LoadFailure,
        VariableMeta(
            name="deflector-load-failure",
            display_name="Mizzen Deflector Load Failure",
            alarm_for="deflector_load",
        ),
    ]
    deflector_load_alarm: Annotated[
        LoadAlarm,
        VariableMeta(
            name="deflector-load-alarm",
            display_name="Mizzen Deflector Load Alarm",
            alarm_for="deflector_load",
        ),
    ]
    deflector_max_load: Annotated[
        MaxLoad,
        VariableMeta(
            name="deflector-max-load",
            display_name="Mizzen Deflector Max Load",
            threshold_for="deflector_load_alarm",
        ),
    ]

    load_ps: Annotated[
        Load,
        Field(validation_alias="st_LoadPs/i_Load"),
        VariableMeta(
            name="ps-load",
            display_name="Checkstay PT",
        ),
    ]
    load_ps_failure: Annotated[
        LoadFailure,
        Field(validation_alias="st_LoadPs/x_Failure"),
        VariableMeta(
            name="ps-load-failure",
            display_name="Mizzen Checkstay PT Load Failure",
            alarm_for="ps_load",
        ),
    ]
    load_sb_failure: Annotated[
        LoadFailure,
        Field(validation_alias="st_LoadSb/x_Failure"),
        VariableMeta(
            name="sb-load-failure",
            display_name="Mizzen Checkstay SB Load Failure",
            alarm_for="sb_load",
        ),
    ]
    max_load_ps: Annotated[
        MaxLoad,
        Field(validation_alias="st_LoadPs/i_MaxLoadSetting"),
        VariableMeta(
            name="max-ps-load",
            display_name="Mizzen Checkstay PT Max Load",
            threshold_for="load_ps_alarm",
        ),
    ]
    load_ps_alarm: Annotated[
        LoadAlarm,
        Field(validation_alias="st_LoadPs/x_MaxLimitReached"),
        VariableMeta(
            name="ps-load-alarm",
            display_name="Mizzen Checkstay PT Load Alarm",
            alarm_for="ps_load",
        ),
    ]
    load_sb: Annotated[
        Load,
        Field(validation_alias="st_LoadSb/i_Load"),
        VariableMeta(
            name="sb-load",
            display_name="Checkstay SB",
        ),
    ]
    max_load_sb: Annotated[
        MaxLoad,
        Field(validation_alias="st_LoadSb/i_MaxLoadSetting"),
        VariableMeta(
            name="max-sb-load",
            display_name="Mizzen Checkstay SB Max Load",
            threshold_for="load_sb_alarm",
        ),
    ]
    load_sb_alarm: Annotated[
        LoadAlarm,
        Field(validation_alias="st_LoadSb/x_MaxLimitReached"),
        VariableMeta(
            name="sb-load-alarm",
            display_name="Mizzen Checkstay SB Load Alarm",
            alarm_for="sb_load",
        ),
    ]


class MizzenCunningham(LoadsModel, ABC):
    TOPIC = "sail-systems/f0504-mizzen-cunningham"
    load: Annotated[
        Load,
        VariableMeta(display_name="Cunningham"),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            display_name="Cunningham", scale_min_label="out", scale_max_label="in"
        ),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class MizzenHalyard(LoadsModel, ABC):
    TOPIC = "sail-systems/fe404-mizzen-halyard-captive-winch"
    load: Annotated[
        Load,
        VariableMeta(display_name="Halyard"),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad


class MizzenHeadsailTackAdjuster(LoadsModel, ABC):
    TOPIC = "sail-systems/f0402-mizzen-headsail-tack-adjuster"
    load: Annotated[
        Load,
        VariableMeta(display_name="Tack"),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            display_name="Tack",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class MizzenOuthaul(LoadsModel, ABC):
    TOPIC = "sail-systems/f0501-mizzen-outhaul"
    # TODO: Read the load pin in the boom (st_LoadLc) once the PLC publishes it, as the IO list does.
    load: Annotated[
        Load,
        VariableMeta(display_name="Outhaul"),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            display_name="Outhaul", scale_min_label="out", scale_max_label="in"
        ),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class MizzenPreventer(LoadsModel, ABC):
    TOPIC = "sail-systems/f0506-mizzen-boom-preventer"
    load: Annotated[
        LoadPinLoad,
        VariableMeta(display_name="Preventer"),
    ]
    load_failure: LoadPinLoadFailure
    load_alarm: LoadPinLoadAlarm
    max_load: LoadPinMaxLoad
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            display_name="Preventer",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class MizzenRunnerPs(LoadsModel, ABC):
    TOPIC = "sail-systems/fe402-mizzen-runner-captive-winch-ps"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Runner Tail PT",
            technical_name="mizzen-runner-tail-ps-load",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    stay_load: Annotated[
        Load,
        Field(validation_alias="i_stayLoad"),
        VariableMeta(
            name="stay_load",
            display_name="Runner Stay PT",
            technical_name="mizzen-runner-stay-ps-load",
        ),
    ]
    block_load: Annotated[
        Load,
        Field(validation_alias="i_blockLoad"),
        VariableMeta(
            name="block_load",
            display_name="Runner Block PT",
            technical_name="mizzen-runner-block-ps-load",
        ),
    ]


class MizzenRunnerSb(LoadsModel, ABC):
    TOPIC = "sail-systems/fe502-mizzen-runner-captive-winch-sb"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Runner Tail SB",
            technical_name="mizzen-runner-tail-sb-load",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    stay_load: Annotated[
        Load,
        Field(validation_alias="i_stayLoad"),
        VariableMeta(
            name="stay_load",
            display_name="Runner Stay SB",
            technical_name="mizzen-runner-stay-sb-load",
        ),
    ]
    block_load: Annotated[
        Load,
        Field(validation_alias="i_blockLoad"),
        VariableMeta(
            name="block_load",
            display_name="Runner Block SB",
            technical_name="mizzen-runner-block-sb-load",
        ),
    ]


class MizzenSheet(LoadsModel, ABC):
    TOPIC = "sail-systems/fe504-mizzen-sheet-captive-winch"
    load: Annotated[BlockLoad, VariableMeta(display_name="Sheet")]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxBlockLoad


class MizzenVang(LoadsModel, ABC):
    TOPIC = "sail-systems/f0502-mizzen-vang"
    load: Annotated[
        Load,
        Field(
            validation_alias="i_Load"
        ),  # Top-level i_Load assumed to be the effective load. st_LoadLc/i_Load is an alternative. Threshold (MaxLoadSetting) not exposed on this topic for ox_LoadAlarm — left open pending clarification.
        VariableMeta(
            display_name="Vang",
            scale_min_label="push",
            scale_max_label="pull",
        ),
    ]
    load_alarm: Annotated[
        LoadAlarm,
        Field(validation_alias="ox_LoadAlarm"),
    ]
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(display_name="Vang", scale_min_label="out", scale_max_label="in"),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition


class StaysailSheetFeederPs(LoadsModel, ABC):
    TOPIC = "sail-systems/fe204-staysail-sheet-ps-feeder"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Sheet PT",
            technical_name="staysail-sheet-ps-load",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad


class StaysailSheetFeederSb(LoadsModel, ABC):
    TOPIC = "sail-systems/fe304-staysail-sheet-sb-feeder"
    load: Annotated[
        Load,
        VariableMeta(
            display_name="Sheet SB",
            technical_name="staysail-sheet-sb-load",
        ),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad


class StaysailStayAdjuster(LoadsModel, ABC):
    TOPIC = "sail-systems/f0104-staysail-stay-adjuster"
    load: Annotated[
        Load,
        VariableMeta(display_name="RTA"),
    ]
    load_failure: LoadFailure
    load_alarm: LoadAlarm
    max_load: MaxLoad
    relative_position: Annotated[
        RelativePosition,
        VariableMeta(
            display_name="RTA",
            scale_min_label="out",
            scale_max_label="in",
        ),
    ]
    position: Position
    position_failure: PositionFailure
    max_position_alarm: MaxPositionAlarm
    min_position_alarm: MinPositionAlarm
    max_position: MaxPosition
    min_position: MinPosition

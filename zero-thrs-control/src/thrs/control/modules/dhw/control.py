from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Annotated, Literal, Self

import structlog
from pydantic import Field, model_validator
from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controller_set import ControllerSet
from thrs.control.modules.dhw.io import DhwControlValues, DhwSensorValues
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.alarms import BaseAlarms, Severity, alarm
from thrs.input_output.base import Stamped, ThrsValues, component_meta
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.controllers import (
    PidControllerValues,
    TanksControllerValues,
)
from thrs.input_output.definitions.units import (
    MINIMUM_PUMP_DUTYPOINT,
    SPECIFIC_HEAT_WATER,
    Celsius,
    DeltaT,
    Dutypoint,
    Liter,
    LMin,
    Ratio,
    Seconds,
    TankState,
    Tuning,
    ValvePosition,
    Watt,
)
from thrs.orchestration.module import ModuleDescription


class DhwControlMode(ControlMode):
    boosting_mode: str
    filling_mode: str

    @property
    def is_boosting_idle(self) -> bool:
        return self.boosting_mode == "idle"

    @property
    def is_boosting(self) -> bool:
        return not self.is_boosting_idle

    @property
    def is_boosting_low_temperature(self) -> bool:
        return self.boosting_mode == "boosting_low_temperature"

    @property
    def is_boosting_high_temperature(self) -> bool:
        return self.boosting_mode == "boosting_high_temperature"

    @property
    def is_boosting_heatpump(self) -> bool:
        return self.boosting_mode == "boosting_heatpump"

    @property
    def is_starting_heatpump(self) -> bool:
        return self.boosting_mode == "starting_heatpump"

    @property
    def is_stopping_heatpump(self) -> bool:
        return self.boosting_mode == "stopping_heatpump"

    @property
    def is_on_heatpump_path(self) -> bool:
        return (
            self.is_starting_heatpump
            or self.is_boosting_heatpump
            or self.is_stopping_heatpump
        )


class DhwParameters(ThrsValues):
    heatpump_on_demand_enabled: Annotated[
        bool,
        Field(
            description="Heatpump on demand: every enabled tank is in use in parallel, and the heatpump warms them continuously. This replaces the sequential filling and boosting logic, so heatpump_boosting_enabled and ht_boosting_enabled are ignored",
        ),
    ] = False
    heatpump_boosting_enabled: bool = False
    ht_boosting_enabled: bool = True
    heatpump_flow_setpoint: Annotated[LMin, Field(ge=0, le=100)] = 25
    heatpump_minimum_flow: Annotated[
        LMin,
        Field(
            description="Water flow through the heat pump that must be measured before the heat pump is switched on",
            gt=0,
            le=100,
        ),
    ] = 20
    heatpump_boosting_start: Annotated[
        Celsius,
        Field(
            description="The heat pump starts boosting a full tank that is colder than this. Once running, it boosts every full tank below heatpump_boosting_target before it stops",
            ge=0,
            le=70,
        ),
    ] = 42
    heatpump_boosting_target: Annotated[
        Celsius,
        Field(
            description="The heat pump boosts a tank up to this temperature",
            ge=0,
            le=70,
        ),
    ] = 45
    heatpump_startup_grace: Annotated[
        Seconds,
        Field(
            description="Time after the heat pump is switched on before the stall guard checks that it heats the tank. The heat pump takes 5 to 10 minutes to deliver heat",
            ge=0,
            le=3600,
        ),
    ] = 600
    heatpump_stopping_timeout: Annotated[
        Seconds,
        Field(
            description="After the heat pump is switched off, water keeps flowing through it until its compressor reads stopped, for at most this long",
            ge=0,
            le=3600,
        ),
    ] = 600
    # The range the DHW heat pump's controller accepts, per its Modbus interface.
    heatpump_temperature_setpoint: Annotated[Celsius, Field(ge=6, le=70)] = 65
    ht_boosting_flow_setpoint: Annotated[LMin, Field(ge=0, le=100)] = 10
    ht_boosting_start: Annotated[
        Celsius,
        Field(
            description="High temperature boosting boosts a full tank that is colder than this",
            ge=0,
            le=100,
        ),
    ] = 45
    ht_boosting_target: Annotated[
        Celsius,
        Field(
            description="High temperature boosting boosts a tank up to this temperature",
            ge=0,
            le=100,
        ),
    ] = 60
    minimum_tank_temperature: Annotated[
        Celsius,
        Field(
            description="Temperature from which a tank can supply the taps",
            ge=0,
            le=100,
        ),
    ] = 42
    maximum_tank_temperature: Annotated[
        Celsius,
        Field(
            description="Highest tank temperature: no boosting target may exceed it, and the tank temperature warning and alarm are raised above it",
            ge=0,
            le=100,
        ),
    ] = 60
    ht_boosting_minimum_delta: Annotated[
        DeltaT,
        Field(
            description="Minimum delta T between the HT boosting source and the tank to start or continue HT boosting",
            gt=0,
            le=20,
        ),
    ] = 3
    boosting_startup_grace: Annotated[
        Seconds,
        Field(
            description="Grace period after high temperature boosting starts on a tank before the stall guard checks heat transfer, covering valve travel and pump ramp",
            ge=0,
            le=3600,
        ),
    ] = 180
    boosting_stall_window: Annotated[
        Seconds,
        Field(
            description="How long boosting heat transfer must stay below boosting_minimum_heat before the tank counts as stalled",
            ge=0,
            le=3600,
        ),
    ] = 120
    boosting_stall_lockout: Annotated[
        Seconds,
        Field(
            description="Lockout before a boosting source boosts a tank again after it stalled on that tank",
            ge=0,
            le=3600,
        ),
    ] = 900
    boosting_minimum_heat: Annotated[
        Watt,
        Field(
            description="Minimum heat transfer to the tank in Watt below which boosting is considered stalled",
            ge=0,
            le=10_000,
        ),
    ] = 1000
    drives_flowcontrol_minimum_setpoint: Annotated[
        ValvePosition,
        Field(
            description="Minimum position of the drives flow-control valve while a tank fills, so enough water keeps flowing past the drives return temperature sensor for it to measure"
        ),
    ] = 0.1
    dc_flowcontrol_minimum_setpoint: Annotated[
        ValvePosition,
        Field(
            description="Minimum position of the DC flow-control valve while a tank fills, so enough water keeps flowing past the DC return temperature sensor for it to measure"
        ),
    ] = 0.1
    minimum_pump_dutypoint: Annotated[
        Dutypoint,
        Field(
            description="Minimum output of the boosting pump controllers",
        ),
    ] = 0.3
    filling_temperature_setpoint: Annotated[Celsius, Field(ge=0, le=100)] = 40
    minimum_tank_level: Annotated[Liter, Field(ge=0, le=300)] = 30
    maximum_tank_level: Annotated[Liter, Field(ge=0, le=275)] = 230
    full_level_lower_band: Annotated[
        Liter,
        Field(
            description="Level above which a non-filling tank counts as full",
            ge=0,
            le=300,
        ),
    ] = 200
    on_demand_fill_pause_temperature: Annotated[
        Celsius,
        Field(
            description="With heatpump on demand, filling the tanks pauses when the water leaving the tanks is colder than this, so a minimum tank temperature is maintained",
            ge=0,
            le=100,
        ),
    ] = 43
    on_demand_fill_resume_temperature: Annotated[
        Celsius,
        Field(
            description="With heatpump on demand, filling the tanks resumes when the water leaving the tanks is at least this warm",
            ge=0,
            le=100,
        ),
    ] = 44.5
    tank1_enabled: bool = True
    tank2_enabled: bool = True
    tank3_enabled: bool = True
    pump_flow_tuning: Tuning = (0.01, 0.001, 0.0)
    dc_flow_tuning: Tuning = (-0.01, -0.001, 0.0)
    drives_flow_tuning: Tuning = (-0.01, -0.001, 0.0)

    @model_validator(mode="after")
    def check_tank_setpoints(self) -> Self:
        if self.minimum_tank_temperature > self.maximum_tank_temperature:
            raise ValueError(
                "Maximum tank temperature must be greater than minimum tank temperature"
            )
        if self.minimum_tank_level > self.maximum_tank_level:
            raise ValueError(
                "Maximum tank level must be greater than minimum tank level"
            )
        if self.full_level_lower_band > self.maximum_tank_level:
            raise ValueError("Full level lower band must not exceed maximum tank level")
        if self.minimum_tank_level > self.full_level_lower_band:
            raise ValueError(
                "Full level lower band must not be below minimum tank level"
            )
        for source, start, target in (
            ("HT", self.ht_boosting_start, self.ht_boosting_target),
            ("Heatpump", self.heatpump_boosting_start, self.heatpump_boosting_target),
        ):
            if start < self.minimum_tank_temperature:
                raise ValueError(
                    f"{source} boosting start must not be below minimum tank temperature"
                )
            if start >= target:
                raise ValueError(
                    f"{source} boosting start must be below {source} boosting target"
                )
            if target > self.maximum_tank_temperature:
                raise ValueError(
                    f"{source} boosting target must not be above maximum tank temperature"
                )
        if self.heatpump_on_demand_enabled:
            if self.on_demand_fill_pause_temperature < self.minimum_tank_temperature:
                raise ValueError(
                    "On demand fill pause temperature must not be below minimum tank temperature"
                )
            if (
                self.on_demand_fill_pause_temperature
                >= self.on_demand_fill_resume_temperature
            ):
                raise ValueError(
                    "On demand fill pause temperature must be below on demand fill resume temperature"
                )
            if self.on_demand_fill_resume_temperature > self.maximum_tank_temperature:
                raise ValueError(
                    "On demand fill resume temperature must not be above maximum tank temperature"
                )
        if self.heatpump_minimum_flow > self.heatpump_flow_setpoint:
            raise ValueError(
                "Heatpump minimum flow must not be above heatpump flow setpoint"
            )
        return self


class DhwControllers(
    ControllerSet[DhwSensorValues, DhwControlValues, DhwParameters, DhwControlMode]
):
    """The dhw controllers, declared with the fields they link to."""


logger = structlog.stdlib.get_logger(__name__)

BoostingSource = Literal["boosting_high_temperature", "boosting_heatpump"]
_VALVE_CLOSING_TIME: Seconds = 90
_MIN_FLOWING_RATE: LMin = 0.1
_BOOSTING_VALVE_OPEN: Ratio = 0.3
_LOW_LEVEL_RECOVERY_BAND: Liter = 10

BOOSTING_SOURCES: tuple[BoostingSource, ...] = (
    "boosting_high_temperature",
    "boosting_heatpump",
)
# zero-termodinamica's bridge reads the heat pump every 10 s: after three missed
# reads the heat pump counts as unavailable.
_HEATPUMP_READING_MAX_AGE = timedelta(seconds=30)
_HEATPUMP_WITHOUT_FLOW_ALARM_DELAY = timedelta(minutes=2)


def _heatpump_reading_age(
    sensor_values: DhwSensorValues, now: datetime
) -> timedelta | None:
    """How old the heat pump's reading is, or None before the first one."""
    heatpump = sensor_values.dhw_heatpump
    return None if heatpump is None else now - heatpump.compressor_speed.timestamp


def _heatpump_read_recently(sensor_values: DhwSensorValues, now: datetime) -> bool:
    age = _heatpump_reading_age(sensor_values, now)
    return age is not None and age <= _HEATPUMP_READING_MAX_AGE


def _compressor_speed(sensor_values: DhwSensorValues, now: datetime) -> Ratio | None:
    """The heat pump's compressor speed, or None without a recent reading."""
    heatpump = sensor_values.dhw_heatpump
    if heatpump is None or not _heatpump_read_recently(sensor_values, now):
        return None
    return heatpump.compressor_speed.value


def _heatpump_flow(sensor_values: DhwSensorValues) -> LMin:
    return sensor_values.dhw_heatpump_heat.flow.value or 0.0


def _boost_start_temperature(
    source: BoostingSource, parameters: DhwParameters
) -> Celsius:
    if source == "boosting_heatpump":
        return parameters.heatpump_boosting_start
    return parameters.ht_boosting_start


def _boost_target_temperature(
    source: BoostingSource, parameters: DhwParameters
) -> Celsius:
    if source == "boosting_heatpump":
        return parameters.heatpump_boosting_target
    return parameters.ht_boosting_target


class Tank:
    def __init__(
        self,
        inlet: Valve,
        outlet: Valve,
        boosting_supply_valve: Valve,
        boosting_return_valve: Valve,
        enabled: bool,
    ) -> None:
        self._inlet = inlet
        self._outlet = outlet
        self._boosting_supply_valve = boosting_supply_valve
        self._boosting_return_valve = boosting_return_valve
        self._enabled = enabled
        self._temperature: Celsius | None = None
        self._level: Liter | None = None

    @property
    def level(self) -> Liter | None:
        return self._level

    @level.setter
    def level(self, level: Liter | None) -> None:
        self._level = level

    @property
    def temperature(self) -> Celsius | None:
        return self._temperature

    @temperature.setter
    def temperature(self, temperature: Celsius | None) -> None:
        self._temperature = temperature

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._enabled = value

    def below_minimum_temperature(self, parameters: DhwParameters) -> bool:
        if self._temperature is None:
            return False
        return self._temperature < parameters.minimum_tank_temperature

    def level_full(self, parameters: DhwParameters) -> bool:
        if self._level is None:
            return False
        return self._level > parameters.full_level_lower_band

    def is_full(self, parameters: DhwParameters, is_filling: bool = False) -> bool:
        return self.level_full(parameters) and not is_filling

    def empty(self, parameters: DhwParameters) -> bool:
        if self._level is None:
            return False
        return self._level < parameters.minimum_tank_level

    def standby(self, parameters: DhwParameters, is_filling: bool = False) -> bool:
        return (
            self._enabled
            and not is_filling
            and self._temperature is not None
            and self.level_full(parameters)
            and not self.below_minimum_temperature(parameters)
        )

    def boost(self, time: Callable[[], datetime]) -> None:
        for valve in [
            self._boosting_supply_valve,
            self._boosting_return_valve,
        ]:
            if valve.setpoint.value != Valve.OPEN:
                valve.setpoint = Stamped(value=Valve.OPEN, timestamp=time())

    @property
    def boosting_commanded(self) -> bool:
        return (
            self._boosting_supply_valve.setpoint.value == Valve.OPEN
            and self._boosting_return_valve.setpoint.value == Valve.OPEN
        )

    def stop_boosting(self, time: Callable[[], datetime]) -> None:
        for valve in [self._boosting_supply_valve, self._boosting_return_valve]:
            if valve.setpoint.value != Valve.CLOSED:
                valve.setpoint = Stamped(value=Valve.CLOSED, timestamp=time())

    def boostable(self, parameters: DhwParameters, is_filling: bool = False) -> bool:
        return (
            self._enabled
            and not is_filling
            and self.level_full(parameters)
            and self.below_minimum_temperature(parameters)
        )

    def boostable_by(self, source: BoostingSource, parameters: DhwParameters) -> bool:
        return self._full_and_below(
            _boost_start_temperature(source, parameters), parameters
        )

    def continuable_by(self, source: BoostingSource, parameters: DhwParameters) -> bool:
        """Whether a source that is already running may take this tank."""
        return self._full_and_below(
            _boost_target_temperature(source, parameters), parameters
        )

    def _full_and_below(self, temperature: Celsius, parameters: DhwParameters) -> bool:
        return (
            self._enabled
            and self.level_full(parameters)
            and self._temperature is not None
            and self._temperature < temperature
        )

    def boost_sustainable(
        self, source: BoostingSource, parameters: DhwParameters
    ) -> bool:
        return (
            self._enabled
            and self.level_full(parameters)
            and (
                self._temperature is None
                or self._temperature < _boost_target_temperature(source, parameters)
            )
        )

    def fill(self, time: Callable[[], datetime]) -> None:
        if self._inlet.setpoint.value != Valve.OPEN:
            self._inlet.setpoint = Stamped(value=Valve.OPEN, timestamp=time())

    def stop_filling(self, time: Callable[[], datetime]) -> None:
        if self._inlet.setpoint.value != Valve.CLOSED:
            self._inlet.setpoint = Stamped(value=Valve.CLOSED, timestamp=time())

    def fillable(self, parameters: DhwParameters, is_filling: bool = False) -> bool:
        if is_filling or self._level is None:
            return False
        return self._enabled and not self.level_full(parameters)

    def use(self, time: Callable[[], datetime]) -> None:
        if self._outlet.setpoint.value != Valve.OPEN:
            self._outlet.setpoint = Stamped(value=Valve.OPEN, timestamp=time())

    def stop_use(self, time: Callable[[], datetime]) -> None:
        if self._outlet.setpoint.value != Valve.CLOSED:
            self._outlet.setpoint = Stamped(value=Valve.CLOSED, timestamp=time())


def _read_tanks(
    tanks: list[Tank], sensor_values: DhwSensorValues, parameters: DhwParameters
) -> None:
    temperatures = [
        sensor_values.dhw_temperature_tank1.temperature.value,
        sensor_values.dhw_temperature_tank2.temperature.value,
        sensor_values.dhw_temperature_tank3.temperature.value,
    ]

    levels = [
        sensor_values.dhw_level_tank1.level.value,
        sensor_values.dhw_level_tank2.level.value,
        sensor_values.dhw_level_tank3.level.value,
    ]

    enableds = [
        parameters.tank1_enabled,
        parameters.tank2_enabled,
        parameters.tank3_enabled,
    ]

    for tank, level, temperature, enabled in zip(
        tanks, levels, temperatures, enableds, strict=True
    ):
        tank.level = level
        tank.temperature = temperature
        tank.enabled = enabled


class TanksController:
    def __init__(
        self, tank1: Tank, tank2: Tank, tank3: Tank, time_fn: Callable[[], datetime]
    ) -> None:
        self._time = time_fn
        self._tanks = [tank1, tank2, tank3]
        self._filling_tank: Tank | None = None
        self._boosting_tank: Tank | None = None
        self._boost_candidates: dict[BoostingSource, Tank | None] = dict.fromkeys(
            BOOSTING_SOURCES
        )
        self._tank_in_use: Tank | None = None
        self._boost_lockout_until: dict[tuple[Tank, BoostingSource], datetime] = {}
        self._boosting_tank_recovered = False

    @property
    def available_tanks(self) -> list[Tank]:
        return [
            tank
            for tank in self._tanks
            if tank is not self._tank_in_use
            and tank is not self._filling_tank
            and tank is not self._boosting_tank
            and tank.enabled
        ]

    @property
    def tanks(self) -> list[Tank]:
        return self._tanks

    def release(self) -> None:
        """Drop every tank role and lockout, so the next call selects them afresh."""
        self._tank_in_use = None
        self._filling_tank = None
        self._boosting_tank = None
        self._boost_candidates = dict.fromkeys(BOOSTING_SOURCES)
        self._boost_lockout_until = {}

    def _update_tank_states(
        self, sensor_values: DhwSensorValues, parameters: DhwParameters
    ) -> None:
        _read_tanks(self._tanks, sensor_values, parameters)

    def _select_tank_in_use(self, parameters: DhwParameters) -> None:
        replacement = None
        if self._tank_in_use and (
            self._tank_in_use.empty(parameters) or not self._tank_in_use.enabled
        ):
            self._tank_in_use.stop_use(self._time)
            self._tank_in_use = (
                None  # Don't wait for valve to close as we always need water available
            )

        elif self._tank_in_use and self._tank_in_use.below_minimum_temperature(
            parameters
        ):
            # Only stop using a cold tank if a replacement is available
            replacement = self._next_good_tank_in_use(parameters)
            if replacement is not None:
                self._tank_in_use.stop_use(self._time)
                self._tank_in_use = None

        if self._tank_in_use is None:
            chosen = (
                replacement
                or self._next_good_tank_in_use(parameters)
                or self._fallback_tank_in_use(parameters)
            )
            if chosen is not None:
                # A tank in use cannot also be filling or boosting
                if chosen is self._filling_tank:
                    self._filling_tank = None
                if chosen is self._boosting_tank:
                    chosen.stop_boosting(self._time)
                    self._boosting_tank = None
                self._tank_in_use = chosen
                self._tank_in_use.use(self._time)

    def _next_good_tank_in_use(self, parameters: DhwParameters) -> Tank | None:
        return next(
            (tank for tank in self.available_tanks if tank.standby(parameters)),
            None,
        )

    def _fallback_tank_in_use(self, parameters: DhwParameters) -> Tank | None:
        # Last resort when no tank qualifies as standby: keep hot water available
        # by serving the warmest tank that still holds water
        return max(
            (
                tank
                for tank in self._tanks
                if tank.enabled
                and tank.temperature is not None
                and not tank.empty(parameters)
            ),
            key=lambda tank: tank.temperature if tank.temperature is not None else 0,
            default=None,
        )

    def _select_filling_tank(
        self, parameters: DhwParameters, sensor_values: DhwSensorValues
    ) -> None:
        if self._filling_tank and not self._filling_tank.enabled:
            self._filling_tank.stop_filling(self._time)
            self._filling_tank = None  # Disabling overrides the fill in progress, don't wait for the inlet valve to close

        elif self._filling_tank:
            time_to_fill = self.time_to_fill(sensor_values, parameters)
            if (
                time_to_fill and time_to_fill < _VALVE_CLOSING_TIME
            ):  # It takes 90s to close a valve. Flow is decreasing as the tank is filling and as the valve is closing, so 90s should be safe
                self._filling_tank.stop_filling(self._time)
            elif (
                self._filling_tank.level is not None
                and self._filling_tank.level >= parameters.maximum_tank_level
            ):
                self._filling_tank.stop_filling(self._time)

            # Hold the filling slot while the inlet valve travels closed so
            # flow continues to the anticipated maximum and the next tank is
            # not selected into the overlap. The FILLING label therefore
            # persists while the valve turns.
            if self._filling_tank.level_full(parameters) and self._inlets_closed(
                sensor_values
            ):
                self._filling_tank = None

        if self._filling_tank is None:
            self._filling_tank = next(
                (tank for tank in self.available_tanks if tank.fillable(parameters)),
                None,
            )
            self._filling_tank.fill(self._time) if self._filling_tank else None

    def _apply_filling_valves(self) -> None:
        # Close strays left open without a selecting reason. Selected tanks
        # are commanded by _select_tank_in_use/_select_filling_tank; the sweep
        # must not reopen a filling inlet that was just commanded closed on
        # its stop trip while the pointer is held for valve travel.
        for tank in self._tanks:
            if tank is not self._filling_tank:
                tank.stop_filling(self._time)
            if tank is not self._tank_in_use:
                tank.stop_use(self._time)

    def lock_out_boosting_tank(self, source: BoostingSource, until: datetime) -> None:
        if self._boosting_tank is not None:
            self._boost_lockout_until[(self._boosting_tank, source)] = until

    def _in_boost_lockout(self, tank: Tank, source: BoostingSource) -> bool:
        until = self._boost_lockout_until.get((tank, source))
        return until is not None and self._time() < until

    def _select_boost_candidates(
        self, parameters: DhwParameters, running_source: BoostingSource | None
    ) -> None:
        for source in BOOSTING_SOURCES:
            self._boost_candidates[source] = self._boost_candidate_for(
                source, parameters, source == running_source
            )

    def _boost_candidate_for(
        self, source: BoostingSource, parameters: DhwParameters, running: bool
    ) -> Tank | None:
        if (
            self._boosting_tank is not None
            and self._boosting_tank.boost_sustainable(source, parameters)
            and not self._in_boost_lockout(self._boosting_tank, source)
        ):
            return self._boosting_tank

        # Falls through so a tank that stopped qualifying is replaced in the same tick.
        return max(
            (
                tank
                for tank in self.available_tanks
                if (
                    tank.continuable_by(source, parameters)
                    if running
                    else tank.boostable_by(source, parameters)
                )
                and not self._in_boost_lockout(tank, source)
            ),
            key=lambda tank: tank.temperature if tank.temperature is not None else 0,
            default=None,
        )  # prioritize hottest tank for boosting # TODO: this might not be what you want, as one tank might sit full for a long time (with the other two alternating)

    def apply_boosting(self, source: BoostingSource | None) -> None:
        candidate = self._boost_candidates[source] if source is not None else None
        if self._boosting_tank is not None and self._boosting_tank is not candidate:
            self._boosting_tank.stop_boosting(self._time)
            self._boosting_tank = None

        if self._boosting_tank is None and candidate is not None:
            self._boosting_tank = candidate
            self._boosting_tank.boost(self._time)

        self._apply_boosting_valves()

    def _recover_boosting_tank(self, sensor_values: DhwSensorValues) -> None:
        """Take the tank whose boosting valves read open, before a tank in use is chosen.

        Only on the first tick, as after a restart or a switch from manual.
        """
        if self._boosting_tank_recovered:
            return
        self._boosting_tank_recovered = True
        self._boosting_tank = self._tank_boosting_open(
            sensor_values, self.available_tanks
        )

    def hold_boosting(self, sensor_values: DhwSensorValues) -> None:
        """Keep the boosting tank's valves open, whatever its temperature or lockout.

        Without a boosting tank, as when it became the tank in use, it takes the
        tank whose boosting valves read open, else the heat pump's candidate. The
        tank in use is the last resort: after heat pump on demand it can be the
        only tank with a path for the flow.
        """
        if self._boosting_tank is None:
            self._boosting_tank = (
                self._tank_boosting_open(sensor_values, self.available_tanks)
                or self._boost_candidates["boosting_heatpump"]
                or self._tank_boosting_open(
                    sensor_values, [self._tank_in_use] if self._tank_in_use else []
                )
            )
        self._apply_boosting_valves()

    def _tank_boosting_open(
        self, sensor_values: DhwSensorValues, candidates: list[Tank]
    ) -> Tank | None:
        boosting_valves = [
            (
                sensor_values.dhw_switch_tank1_boosting_supply,
                sensor_values.dhw_switch_tank1_boosting_return,
            ),
            (
                sensor_values.dhw_switch_tank2_boosting_supply,
                sensor_values.dhw_switch_tank2_boosting_return,
            ),
            (
                sensor_values.dhw_switch_tank3_boosting_supply,
                sensor_values.dhw_switch_tank3_boosting_return,
            ),
        ]
        return next(
            (
                tank
                for tank, (supply, returns) in zip(
                    self._tanks, boosting_valves, strict=True
                )
                if tank in candidates
                and supply.position_rel.value > _BOOSTING_VALVE_OPEN
                and returns.position_rel.value > _BOOSTING_VALVE_OPEN
            ),
            None,
        )

    def _apply_boosting_valves(self) -> None:
        for tank in self._tanks:
            if tank is self._boosting_tank:
                tank.boost(self._time)
            else:
                tank.stop_boosting(self._time)

    @staticmethod
    def _inlets_closed(sensor_values: DhwSensorValues) -> bool:
        return all(
            filling_valve.position_rel.value < (Valve.CLOSED + 0.001)
            for filling_valve in [
                sensor_values.dhw_switch_tank1_inlet,
                sensor_values.dhw_switch_tank2_inlet,
                sensor_values.dhw_switch_tank3_inlet,
            ]
        )

    @property
    def filling(self) -> bool:
        return self._filling_tank is not None

    @property
    def boosting(self) -> bool:
        return self._boosting_tank is not None

    @property
    def boosting_tank(self) -> Tank | None:
        return self._boosting_tank

    def boost_candidate(self, source: BoostingSource) -> Tank | None:
        return self._boost_candidates[source]

    @property
    def boost_demand(self) -> bool:
        return any(
            candidate is not None for candidate in self._boost_candidates.values()
        )

    def time_to_fill(
        self, sensor_values: DhwSensorValues, parameters: DhwParameters
    ) -> Seconds | None:
        if (
            self._filling_tank is None
            or self._filling_tank.level is None
            or sensor_values.dhw_freshwater_flow_supply.flow.value <= 0
        ):
            return None
        return max(
            0.0,
            (parameters.maximum_tank_level - self._filling_tank.level)
            / sensor_values.dhw_freshwater_flow_supply.flow.value
            * 60,
        )

    @staticmethod
    def boosting_heat(
        sensor_values: DhwSensorValues, boosting_mode: str
    ) -> Watt | None:
        if boosting_mode == "boosting_heatpump":
            heat = sensor_values.dhw_heatpump_heat.heat.value
        elif boosting_mode == "boosting_high_temperature":
            heat = sensor_values.dhw_consumers_exchanger.heat.value
        else:
            return None
        return heat

    def time_to_hot(
        self,
        sensor_values: DhwSensorValues,
        parameters: DhwParameters,
        boosting_mode: str,
    ) -> Seconds | None:
        if self._boosting_tank is None:
            return None
        level = self._boosting_tank.level
        temperature = self._boosting_tank.temperature
        if level is None or temperature is None:
            return None
        heat = self.boosting_heat(sensor_values, boosting_mode)
        if heat is None or heat <= 0:
            return None
        target = _boost_target_temperature(
            "boosting_heatpump"
            if boosting_mode == "boosting_heatpump"
            else "boosting_high_temperature",
            parameters,
        )
        # Level in liters approximates mass in kg for water.
        energy = level * SPECIFIC_HEAT_WATER * (target - temperature)
        return max(0.0, energy / heat)

    def step(
        self,
        sensor_values: DhwSensorValues,
        parameters: DhwParameters,
        running_source: BoostingSource | None,
    ) -> None:
        """Select the tanks; running_source may continue on any tank below its target."""
        self._update_tank_states(sensor_values, parameters)
        self._recover_boosting_tank(sensor_values)
        self._select_tank_in_use(parameters)
        self._select_filling_tank(parameters, sensor_values)
        self._apply_filling_valves()
        self._select_boost_candidates(parameters, running_source)

    def tank_state(self, tank: Tank, parameters: DhwParameters) -> TankState:
        if not tank.enabled:
            return TankState.DISABLED
        if tank is self._filling_tank:
            return TankState.FILLING
        if tank is self._boosting_tank:
            return TankState.BOOSTING
        if tank is self._tank_in_use:
            return TankState.IN_USE
        if tank in self._enabled_boost_candidates(parameters) or tank.boostable(
            parameters
        ):
            return TankState.NEEDS_BOOST
        if tank.fillable(parameters):
            return TankState.NEEDS_FILL
        return TankState.STANDBY

    def _enabled_boost_candidates(self, parameters: DhwParameters) -> list[Tank]:
        enabled = {
            "boosting_high_temperature": parameters.ht_boosting_enabled,
            "boosting_heatpump": parameters.heatpump_boosting_enabled,
        }
        return [
            candidate
            for source, candidate in self._boost_candidates.items()
            if candidate is not None and enabled[source]
        ]

    def values(
        self,
        sensor_values: DhwSensorValues,
        parameters: DhwParameters,
        control_mode: DhwControlMode,
    ) -> TanksControllerValues:
        time = self._time()
        return TanksControllerValues(
            tank1_state=Stamped(
                value=self.tank_state(self._tanks[0], parameters), timestamp=time
            ),
            tank2_state=Stamped(
                value=self.tank_state(self._tanks[1], parameters), timestamp=time
            ),
            tank3_state=Stamped(
                value=self.tank_state(self._tanks[2], parameters), timestamp=time
            ),
            time_to_fill=Stamped(
                value=self.time_to_fill(sensor_values, parameters),
                timestamp=time,
            ),
            time_to_hot=Stamped(
                value=self.time_to_hot(
                    sensor_values, parameters, control_mode.boosting_mode
                ),
                timestamp=time,
            ),
        )


class OnDemandTanksController:
    """Heat pump on demand: the enabled tanks supply the taps and are heated together.

    Every enabled tank keeps its outlet and boosting valves open, and the tanks
    fill together while they stay in use.
    """

    def __init__(self, tanks: list[Tank], time_fn: Callable[[], datetime]) -> None:
        self._time = time_fn
        self._tanks = tanks
        self._filling_wanted = False
        self._low_level = False
        self._water_warm = False
        self._inlets_commanded_open = False

    @property
    def _enabled_tanks(self) -> list[Tank]:
        return [tank for tank in self._tanks if tank.enabled]

    @property
    def _levels(self) -> list[Liter]:
        return [tank.level for tank in self._enabled_tanks if tank.level is not None]

    def _track_low_level(self, parameters: DhwParameters) -> None:
        levels = self._levels
        if not levels:
            self._low_level = False
        elif min(levels) < parameters.minimum_tank_level:
            self._low_level = True
        elif min(levels) >= parameters.minimum_tank_level + _LOW_LEVEL_RECOVERY_BAND:
            self._low_level = False

    def _track_filling_wanted(
        self, sensor_values: DhwSensorValues, parameters: DhwParameters
    ) -> None:
        levels = self._levels
        if not levels:
            self._filling_wanted = False
            return
        time_to_fill = self.time_to_fill(sensor_values, parameters)
        if max(levels) >= parameters.maximum_tank_level or (
            time_to_fill is not None and time_to_fill < _VALVE_CLOSING_TIME
        ):
            self._filling_wanted = False
        elif min(levels) <= parameters.full_level_lower_band:
            self._filling_wanted = True

    def _track_water_temperature(
        self, sensor_values: DhwSensorValues, parameters: DhwParameters
    ) -> None:
        # The sensor sits in the boosting loop, so it reads the tanks' water
        # only while that loop circulates.
        circulating = sensor_values.dhw_flow_boosting.flow.value > _MIN_FLOWING_RATE
        temperature = sensor_values.dhw_temperature_boosting_supply.temperature.value
        if not circulating or temperature < parameters.on_demand_fill_pause_temperature:
            self._water_warm = False
        elif temperature >= parameters.on_demand_fill_resume_temperature:
            self._water_warm = True

    def step(
        self,
        sensor_values: DhwSensorValues,
        parameters: DhwParameters,
        keep_circulating: bool,
    ) -> None:
        """Set the tank valves; keep_circulating holds a loop open through the heat pump.

        With no tank enabled, the tanks whose boosting valves are open keep
        them open while keep_circulating, so the heat pump keeps its flow
        until it has stopped.
        """
        _read_tanks(self._tanks, sensor_values, parameters)
        hold_boosting_valves = keep_circulating and not self._enabled_tanks
        self._track_low_level(parameters)
        self._track_filling_wanted(sensor_values, parameters)
        self._track_water_temperature(sensor_values, parameters)
        self._inlets_commanded_open = self._filling_wanted and (
            self._water_warm or self._low_level
        )
        for tank in self._tanks:
            if not tank.enabled:
                tank.stop_use(self._time)
                tank.stop_filling(self._time)
                if not (hold_boosting_valves and tank.boosting_commanded):
                    tank.stop_boosting(self._time)
                continue
            tank.use(self._time)
            tank.boost(self._time)
            if self._inlets_commanded_open:
                tank.fill(self._time)
            else:
                tank.stop_filling(self._time)

    @property
    def filling(self) -> bool:
        return self._inlets_commanded_open and bool(self._enabled_tanks)

    @property
    def forced_filling(self) -> bool:
        """Whether the tanks fill because they are low, however cold the water is."""
        return self.filling and self._low_level

    @property
    def heat_wanted(self) -> bool:
        return bool(self._enabled_tanks)

    def time_to_fill(
        self, sensor_values: DhwSensorValues, parameters: DhwParameters
    ) -> Seconds | None:
        levels = self._levels
        flow = sensor_values.dhw_freshwater_flow_supply.flow.value
        if not self._inlets_commanded_open or not levels or flow <= 0:
            return None
        # The open tanks level out, so the fullest one reaches the maximum
        # when all of them do.
        remaining = (parameters.maximum_tank_level - max(levels)) * len(levels)
        return max(0.0, remaining / flow * 60)

    def values(
        self, sensor_values: DhwSensorValues, parameters: DhwParameters
    ) -> TanksControllerValues:
        time = self._time()
        tank1_state, tank2_state, tank3_state = (
            Stamped(
                value=TankState.IN_USE if tank.enabled else TankState.DISABLED,
                timestamp=time,
            )
            for tank in self._tanks
        )
        return TanksControllerValues(
            tank1_state=tank1_state,
            tank2_state=tank2_state,
            tank3_state=tank3_state,
            time_to_fill=Stamped(
                value=self.time_to_fill(sensor_values, parameters), timestamp=time
            ),
            time_to_hot=Stamped(value=None, timestamp=time),
        )


class _DhwStateMachine(StateChart["DhwControl"]):
    """Each event takes the first of its transitions whose condition holds."""

    # An error in a guard or action raises instead of becoming an unhandled event.
    catch_errors_as_events = False

    # TODO: re-enable both checks as soon as boosting_low_temperature has
    # transitions, or drop boosting_low_temperature
    validate_disconnected_states = False
    validate_trap_states = False

    idle = State(
        initial=True,
        enter=["_deactivate_pump", "_close_boosting_valves", "_clear_pump_control"],
        exit="_activate_pump",
    )
    # TODO: Low temperature boosting not implemented yet
    boosting_low_temperature = State(enter="_set_valves_to_boosting_low_temperature")
    boosting_high_temperature = State(
        enter="_set_valves_to_boosting_high_temperature",
        exit="_clear_pump_control",
    )
    # Termodinamica: water flows through the heat pump before it is switched on,
    # and until its compressor has stopped after it is switched off.
    starting_heatpump = State(enter="_set_valves_to_boosting_heatpump")
    boosting_heatpump = State(enter="_activate_heatpump", exit="_deactivate_heatpump")
    stopping_heatpump = State(
        enter=["_set_valves_to_boosting_heatpump", "_start_stopping_heatpump"],
        exit=["_note_unconfirmed_heatpump_stop", "_clear_pump_control"],
    )

    try_boosting = (
        # A compressor already running, as after a restart, is stopped first
        stopping_heatpump.from_(idle, cond="_compressor_running")
        # A stale reading does not end boosting, as the heat pump may still run
        | stopping_heatpump.from_(
            boosting_heatpump, cond="not _heatpump_boosting_available"
        )
        | boosting_heatpump.from_(
            starting_heatpump,
            cond="_heatpump_available and _heatpump_flow_confirmed",
        )
        | boosting_high_temperature.from_(
            idle, starting_heatpump, cond="_ht_boosting_available"
        )
        | boosting_high_temperature.from_(
            stopping_heatpump, cond="_heatpump_stopped and _ht_boosting_available"
        )
        | starting_heatpump.from_(
            idle,
            boosting_high_temperature,
            cond="_heatpump_available and _heatpump_boosting_available",
        )
        | starting_heatpump.from_(
            stopping_heatpump,
            cond="_heatpump_stopped and _heatpump_available and _heatpump_boosting_available",
        )
        | idle.from_(
            starting_heatpump,
            cond="not _heatpump_available or not _heatpump_boosting_available",
        )
        | idle.from_(stopping_heatpump, cond="_heatpump_stopped")
        | idle.from_(boosting_high_temperature, cond="not _ht_boosting_available")
    )


class DhwControl(
    Control[
        DhwSensorValues,
        DhwControlValues,
        DhwParameters,
        DhwControlMode,
        "DhwControllerState",
    ],
    DhwControllers,
):
    dhw_pump_flow_controller = DhwControllers.pid(
        measurement=lambda sensor_values: sensor_values.dhw_flow_boosting.flow,
        actuator=lambda control_values: control_values.dhw_pump.dutypoint,
        target=lambda parameters, mode: (
            parameters.ht_boosting_flow_setpoint
            if mode.is_boosting_high_temperature
            else parameters.heatpump_flow_setpoint
        ),
        tuning=lambda parameters: parameters.pump_flow_tuning,
        output_limits=(lambda parameters: parameters.minimum_pump_dutypoint, 1.0),
    )

    dhw_drives_flow_controller = DhwControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.dhw_temperature_drives_return.temperature
        ),
        actuator=lambda control_values: control_values.dhw_flowcontrol_drives.setpoint,
        target=lambda parameters: parameters.filling_temperature_setpoint,
        tuning=lambda parameters: parameters.drives_flow_tuning,
        output_limits=(
            lambda parameters: parameters.drives_flowcontrol_minimum_setpoint,
            1.0,
        ),
    )

    dhw_dc_flow_controller = DhwControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.dhw_temperature_dc_return.temperature
        ),
        actuator=lambda control_values: control_values.dhw_flowcontrol_dc.setpoint,
        target=lambda parameters: parameters.filling_temperature_setpoint,
        tuning=lambda parameters: parameters.dc_flow_tuning,
        output_limits=(
            lambda parameters: parameters.dc_flowcontrol_minimum_setpoint,
            1.0,
        ),
    )

    def __init__(
        self,
        parameters: DhwParameters,
        time_fn: Callable[[], datetime],
    ) -> None:
        self._parameters = parameters
        self._time = time_fn
        self._current_values, self._current_controller_state = self.initial()
        self._boosting_entered_at: datetime | None = None
        self._boosting_startup_grace: Seconds = 0
        self._boosting_shortfall_since: datetime | None = None
        self._stall_tracking_key: tuple[BoostingSource, Tank] | None = None
        self._stopping_heatpump_since: datetime | None = None
        # Set when stopping gave up on the compressor, so idle does not stop it
        # again until it reads stopped.
        self._heatpump_stop_unconfirmed = False

        # Starting with a mode set skips idle's enter actions: the first outputs are
        # the initial control values.
        self._state: str = _DhwStateMachine.idle.value
        self._state_machine = _DhwStateMachine(model=self, state_field="_state")
        self._tanks_controller = TanksController(
            tank1=Tank(
                inlet=self._current_values.dhw_switch_tank1_inlet,
                outlet=self._current_values.dhw_switch_tank1_outlet,
                boosting_supply_valve=self._current_values.dhw_switch_tank1_boosting_supply,
                boosting_return_valve=self._current_values.dhw_switch_tank1_boosting_return,
                enabled=self._parameters.tank1_enabled,
            ),
            tank2=Tank(
                inlet=self._current_values.dhw_switch_tank2_inlet,
                outlet=self._current_values.dhw_switch_tank2_outlet,
                boosting_supply_valve=self._current_values.dhw_switch_tank2_boosting_supply,
                boosting_return_valve=self._current_values.dhw_switch_tank2_boosting_return,
                enabled=self._parameters.tank2_enabled,
            ),
            tank3=Tank(
                inlet=self._current_values.dhw_switch_tank3_inlet,
                outlet=self._current_values.dhw_switch_tank3_outlet,
                boosting_supply_valve=self._current_values.dhw_switch_tank3_boosting_supply,
                boosting_return_valve=self._current_values.dhw_switch_tank3_boosting_return,
                enabled=self._parameters.tank3_enabled,
            ),
            time_fn=self._time,
        )
        self._on_demand_tanks_controller = OnDemandTanksController(
            self._tanks_controller.tanks, self._time
        )
        # After the tanks controllers: the pump flow's Target reads the mode.
        self._build_controllers()

    @property
    def _on_demand(self) -> bool:
        return self._parameters.heatpump_on_demand_enabled

    def _tanks_controller_values(
        self, sensor_values: DhwSensorValues
    ) -> TanksControllerValues:
        if self._on_demand:
            return self._on_demand_tanks_controller.values(
                sensor_values, self._parameters
            )
        return self._tanks_controller.values(
            sensor_values=sensor_values,
            parameters=self._parameters,
            control_mode=self.mode,
        )

    @property
    def _filling(self) -> bool:
        if self._on_demand:
            return self._on_demand_tanks_controller.filling
        return self._tanks_controller.filling

    def _update_controller_state(self, sensor_values: DhwSensorValues) -> None:
        self._current_controller_state = DhwControllerState.from_controllers(
            self,
            dhw_tanks_controller=self._tanks_controller_values(sensor_values),
            parameters=self._parameters,
            control_mode=self.mode,
        )

    @property
    def parameters(self) -> DhwParameters:
        return self._parameters

    def update_parameters(self, parameters: DhwParameters) -> None:
        self._parameters = parameters

    @property
    def mode(self) -> DhwControlMode:
        filling_mode: str = "filling" if self._filling else "idle"
        return DhwControlMode(boosting_mode=self._state, filling_mode=filling_mode)

    def initial(self) -> tuple[DhwControlValues, DhwControllerState]:
        timestamp = self._time()
        return (
            DhwControlValues.initial(timestamp),
            DhwControllerState.initial(timestamp),
        )

    def control(
        self, sensor_values: DhwSensorValues
    ) -> tuple[DhwControlValues, DhwControllerState]:
        if self._compressor_stopped(sensor_values):
            self._heatpump_stop_unconfirmed = False
        if self._on_demand:
            self._tanks_controller.release()
            self._on_demand_tanks_controller.step(
                sensor_values,
                self._parameters,
                keep_circulating=self.mode.is_boosting_heatpump
                or self.mode.is_stopping_heatpump,
            )
            self._state_machine.try_boosting(sensor_values)
        else:
            self._lock_out_stalled_boosting_tank(sensor_values)
            self._tanks_controller.step(
                sensor_values,
                self._parameters,
                "boosting_heatpump" if self.mode.is_boosting_heatpump else None,
            )
            self._state_machine.try_boosting(sensor_values)
            if self.mode.is_stopping_heatpump:
                self._tanks_controller.hold_boosting(sensor_values)
            else:
                self._tanks_controller.apply_boosting(self._boosting_source)
        self._track_boosting_stall()
        self._enforce_boosting_source_valves()
        self._enforce_heatpump_setpoint()
        self._enable_filling_flow_control(sensor_values)
        self._control_filling_flow(sensor_values)
        self._control_boosting_flow(sensor_values)

        self._update_controller_state(sensor_values)

        return (self._current_values, self._current_controller_state)

    def _ht_sufficient_boosting_heat(self, sensor_values: DhwSensorValues) -> bool:
        candidate = self._tanks_controller.boost_candidate("boosting_high_temperature")
        if candidate is None or candidate.temperature is None:
            return False

        delta = (
            sensor_values.consumers_temperature_dhw_supply.temperature.value
            - candidate.temperature
        )

        return (
            delta > self._parameters.ht_boosting_minimum_delta
            and sensor_values.consumers_flow_dhw.flow.value > _MIN_FLOWING_RATE
        )

    def _ht_boosting_available(self, sensor_values: DhwSensorValues) -> bool:
        return (
            self._parameters.ht_boosting_enabled
            and self._ht_sufficient_boosting_heat(sensor_values)
        )

    def _heatpump_boosting_available(self, sensor_values: DhwSensorValues) -> bool:
        if self._on_demand:
            return self._on_demand_tanks_controller.heat_wanted
        # The heatpump is the fallback source, so it is only used when high temperature boosting is unavailable.
        return (
            self._tanks_controller.boost_candidate("boosting_heatpump") is not None
            and self._parameters.heatpump_boosting_enabled
            and not self._ht_boosting_available(sensor_values)
        )

    def _heatpump_available(self, sensor_values: DhwSensorValues) -> bool:
        return _heatpump_read_recently(sensor_values, self._time())

    def _heatpump_flow_confirmed(self, sensor_values: DhwSensorValues) -> bool:
        return _heatpump_flow(sensor_values) >= self._parameters.heatpump_minimum_flow

    def _compressor_running(self, sensor_values: DhwSensorValues) -> bool:
        speed = _compressor_speed(sensor_values, self._time())
        return speed is not None and speed > 0 and not self._heatpump_stop_unconfirmed

    def _compressor_stopped(self, sensor_values: DhwSensorValues) -> bool:
        return _compressor_speed(sensor_values, self._time()) == 0

    def _stopping_heatpump_timed_out(self) -> bool:
        return (
            self._stopping_heatpump_since is not None
            and (self._time() - self._stopping_heatpump_since).total_seconds()
            >= self._parameters.heatpump_stopping_timeout
        )

    def _heatpump_stopped(self, sensor_values: DhwSensorValues) -> bool:
        return (
            self._compressor_stopped(sensor_values)
            or self._stopping_heatpump_timed_out()
        )

    @property
    def _boosting_source(self) -> BoostingSource | None:
        match self._state:
            case "boosting_high_temperature":
                return "boosting_high_temperature"
            case "starting_heatpump" | "boosting_heatpump" | "stopping_heatpump":
                return "boosting_heatpump"
            case _:
                return None

    @property
    def _heating_source(self) -> BoostingSource | None:
        """The source that is meant to heat the tank now, which the stall guard watches."""
        match self._state:
            case "boosting_high_temperature" | "boosting_heatpump":
                return self._state
            case _:
                return None

    def _boosting_shortfall_duration(
        self, sensor_values: DhwSensorValues, mode_name: BoostingSource
    ) -> timedelta:
        if (
            self._boosting_entered_at is None
            or (self._time() - self._boosting_entered_at).total_seconds()
            < self._boosting_startup_grace
        ):
            self._boosting_shortfall_since = None
            return timedelta(0)

        heat = self._tanks_controller.boosting_heat(sensor_values, mode_name)
        if heat is not None and heat >= self._parameters.boosting_minimum_heat:
            self._boosting_shortfall_since = None
            return timedelta(0)

        if self._boosting_shortfall_since is None:
            self._boosting_shortfall_since = self._time()
            return timedelta(0)

        return self._time() - self._boosting_shortfall_since

    def _boosting_stalled(
        self, sensor_values: DhwSensorValues, mode_name: BoostingSource
    ) -> bool:
        shortfall = self._boosting_shortfall_duration(sensor_values, mode_name)
        if shortfall.total_seconds() < self._parameters.boosting_stall_window:
            return False

        heat = self._tanks_controller.boosting_heat(sensor_values, mode_name)
        logger.info(
            "Boosting stalled, locking out tank",
            mode=mode_name,
            heat_w=heat,
            minimum_heat_w=self._parameters.boosting_minimum_heat,
            shortfall_s=shortfall.total_seconds(),
        )
        self._boosting_shortfall_since = None
        return True

    def _lock_out_stalled_boosting_tank(self, sensor_values: DhwSensorValues) -> None:
        source = self._heating_source
        if source is None or not self._boosting_stalled(sensor_values, source):
            return
        self._tanks_controller.lock_out_boosting_tank(
            source,
            self._time() + timedelta(seconds=self._parameters.boosting_stall_lockout),
        )

    def _track_boosting_stall(self) -> None:
        # A new source or tank restarts the startup grace, since its valves still have to travel.
        source = self._heating_source
        tank = self._tanks_controller.boosting_tank
        tracking_key = (
            (source, tank) if source is not None and tank is not None else None
        )
        if tracking_key == self._stall_tracking_key:
            return
        # A heat pump that is already running only waits for its valves on another tank.
        heatpump_starts = source == "boosting_heatpump" and (
            self._stall_tracking_key is None
            or self._stall_tracking_key[0] != "boosting_heatpump"
        )
        self._boosting_startup_grace = (
            self._parameters.heatpump_startup_grace
            if heatpump_starts
            else self._parameters.boosting_startup_grace
        )
        self._stall_tracking_key = tracking_key
        self._boosting_entered_at = self._time() if tracking_key is not None else None
        self._boosting_shortfall_since = None

    @staticmethod
    def _inlets_open(sensor_values: DhwSensorValues, tolerance: float = 0.01) -> bool:
        return any(
            inlet.position_rel.value > tolerance
            for inlet in [
                sensor_values.dhw_switch_tank1_inlet,
                sensor_values.dhw_switch_tank2_inlet,
                sensor_values.dhw_switch_tank3_inlet,
            ]
        )

    def _enable_filling_flow_control(self, sensor_values: DhwSensorValues) -> None:
        # Keep flow while filling or while inlet valves are still traveling
        # closed, so the time_to_fill anticipation (90s valve travel) still
        # lands near maximum_tank_level. Covers the disable path, which clears
        # the pointer without waiting for travel.
        filling_flow = self._filling or self._inlets_open(sensor_values)
        if filling_flow:
            for controller in [
                self.dhw_drives_flow_controller,
                self.dhw_dc_flow_controller,
            ]:
                if not controller.enabled():
                    controller.enable()

        if (
            not self._drives_heat_available(sensor_values)
            and self.dhw_drives_flow_controller.enabled()
        ):
            self.dhw_drives_flow_controller.disable()
            self._current_values.dhw_flowcontrol_drives.setpoint = Stamped(
                value=Valve.CLOSED, timestamp=self._time()
            )

        if not filling_flow:
            for controller in [
                self.dhw_drives_flow_controller,
                self.dhw_dc_flow_controller,
            ]:
                if controller.enabled():
                    controller.disable()
                self._current_values.dhw_flowcontrol_drives.setpoint = Stamped(
                    value=Valve.CLOSED, timestamp=self._time()
                )
                self._current_values.dhw_flowcontrol_dc.setpoint = Stamped(
                    value=Valve.CLOSED, timestamp=self._time()
                )

    def _control_filling_flow(self, sensor_values: DhwSensorValues) -> None:
        self.dhw_drives_flow_controller.step(sensor_values)
        self.dhw_dc_flow_controller.step(sensor_values)
        if self._on_demand and self._on_demand_tanks_controller.forced_filling:
            self._open_filling_flow_control()

    def _open_filling_flow_control(self) -> None:
        """Fill as fast as the plant allows, where the controllers would throttle cold water."""
        for controller, valve in [
            (
                self.dhw_drives_flow_controller,
                self._current_values.dhw_flowcontrol_drives,
            ),
            (self.dhw_dc_flow_controller, self._current_values.dhw_flowcontrol_dc),
        ]:
            if controller.enabled():
                valve.setpoint = Stamped(value=Valve.OPEN, timestamp=self._time())

    def _boosting_loop_open(
        self, sensor_values: DhwSensorValues, tolerance: Ratio = _BOOSTING_VALVE_OPEN
    ) -> bool:
        source_open = any(
            valve.position_rel.value > tolerance
            for valve in [
                sensor_values.dhw_switch_low_temperature,
                sensor_values.dhw_switch_heatpump,
                sensor_values.dhw_switch_high_temperature,
            ]
        )

        tank_boosting_valves_open = any(
            supply.position_rel.value > tolerance
            and returns.position_rel.value > tolerance
            for supply, returns in [
                (
                    sensor_values.dhw_switch_tank1_boosting_supply,
                    sensor_values.dhw_switch_tank1_boosting_return,
                ),
                (
                    sensor_values.dhw_switch_tank2_boosting_supply,
                    sensor_values.dhw_switch_tank2_boosting_return,
                ),
                (
                    sensor_values.dhw_switch_tank3_boosting_supply,
                    sensor_values.dhw_switch_tank3_boosting_return,
                ),
            ]
        )
        return source_open and tank_boosting_valves_open

    def _control_boosting_flow(self, sensor_values: DhwSensorValues) -> None:
        # The boosting valves take ~90s to travel, so hold the pump until the loop is open to avoid deadheading it and saturating the controller.
        if not self.mode.is_boosting or not self._boosting_loop_open(sensor_values):
            self._clear_pump_control(sensor_values)
            if self._current_values.dhw_pump.on.value is not False:
                self._current_values.dhw_pump.on = Stamped(
                    value=False, timestamp=self._time()
                )
            return

        if not self.dhw_pump_flow_controller.enabled():
            self.dhw_pump_flow_controller.enable()
        if self._current_values.dhw_pump.on.value is not True:
            self._current_values.dhw_pump.on = Stamped(
                value=True, timestamp=self._time()
            )
        self.dhw_pump_flow_controller.step(sensor_values)

    def _drives_heat_available(self, sensor_values: DhwSensorValues) -> bool:
        return sensor_values.drives_flow_recovery.flow.value > _MIN_FLOWING_RATE

    def _set_valves_to_boosting_low_temperature(
        self, sensor_values: DhwSensorValues
    ) -> None:
        self._current_values.dhw_switch_low_temperature.setpoint = Stamped(
            value=1.0, timestamp=self._time()
        )
        self._current_values.dhw_switch_high_temperature.setpoint = Stamped(
            value=0.0, timestamp=self._time()
        )
        self._current_values.dhw_switch_heatpump.setpoint = Stamped(
            value=0.0, timestamp=self._time()
        )

    def _set_valves_to_boosting_high_temperature(
        self, sensor_values: DhwSensorValues
    ) -> None:
        self._current_values.dhw_switch_low_temperature.setpoint = Stamped(
            value=0.0, timestamp=self._time()
        )
        self._current_values.dhw_switch_high_temperature.setpoint = Stamped(
            value=1.0, timestamp=self._time()
        )
        self._current_values.dhw_switch_heatpump.setpoint = Stamped(
            value=0.0, timestamp=self._time()
        )

    def _set_valves_to_boosting_heatpump(self, sensor_values: DhwSensorValues) -> None:
        self._current_values.dhw_switch_low_temperature.setpoint = Stamped(
            value=0.0, timestamp=self._time()
        )
        self._current_values.dhw_switch_high_temperature.setpoint = Stamped(
            value=0.0, timestamp=self._time()
        )
        self._current_values.dhw_switch_heatpump.setpoint = Stamped(
            value=1.0, timestamp=self._time()
        )

    def _close_boosting_valves(self, sensor_values: DhwSensorValues) -> None:
        self._current_values.dhw_switch_low_temperature.setpoint = Stamped(
            value=0.0, timestamp=self._time()
        )
        self._current_values.dhw_switch_high_temperature.setpoint = Stamped(
            value=0.0, timestamp=self._time()
        )
        self._current_values.dhw_switch_heatpump.setpoint = Stamped(
            value=0.0, timestamp=self._time()
        )

    def _enforce_boosting_source_valves(self) -> None:
        if self.mode.is_boosting_high_temperature:
            targets = (Valve.CLOSED, Valve.OPEN, Valve.CLOSED)
        elif self.mode.is_on_heatpump_path:
            targets = (Valve.CLOSED, Valve.CLOSED, Valve.OPEN)
        elif self.mode.is_boosting_low_temperature:
            targets = (Valve.OPEN, Valve.CLOSED, Valve.CLOSED)
        else:
            targets = (Valve.CLOSED, Valve.CLOSED, Valve.CLOSED)
        for valve, target in zip(
            [
                self._current_values.dhw_switch_low_temperature,
                self._current_values.dhw_switch_high_temperature,
                self._current_values.dhw_switch_heatpump,
            ],
            targets,
            strict=True,
        ):
            if valve.setpoint.value != target:
                valve.setpoint = Stamped(value=target, timestamp=self._time())

    def _activate_pump(self, sensor_values: DhwSensorValues) -> None:
        self._current_values.dhw_pump.on = Stamped(value=True, timestamp=self._time())

    def _deactivate_pump(self, sensor_values: DhwSensorValues) -> None:
        self._current_values.dhw_pump.on = Stamped(value=False, timestamp=self._time())
        self._current_values.dhw_pump.dutypoint = Stamped(
            value=MINIMUM_PUMP_DUTYPOINT, timestamp=self._time()
        )

    def _activate_heatpump(self, sensor_values: DhwSensorValues) -> None:
        self._current_values.dhw_heatpump.on = Stamped(
            value=True, timestamp=self._time()
        )
        self._current_values.dhw_heatpump.temperature_setpoint = Stamped(
            value=self._parameters.heatpump_temperature_setpoint, timestamp=self._time()
        )

    def _enforce_heatpump_setpoint(self) -> None:
        if self.mode.is_boosting_heatpump:
            self._current_values.dhw_heatpump.temperature_setpoint = Stamped(
                value=self._parameters.heatpump_temperature_setpoint,
                timestamp=self._time(),
            )

    def _deactivate_heatpump(self, sensor_values: DhwSensorValues) -> None:
        self._current_values.dhw_heatpump.on = Stamped(
            value=False, timestamp=self._time()
        )

    def _start_stopping_heatpump(self, sensor_values: DhwSensorValues) -> None:
        self._stopping_heatpump_since = self._time()

    def _note_unconfirmed_heatpump_stop(self, sensor_values: DhwSensorValues) -> None:
        self._stopping_heatpump_since = None
        if not self._compressor_stopped(sensor_values):
            logger.warning(
                "Stopped the flow through the heat pump without its compressor reading stopped",
                stopping_timeout_s=self._parameters.heatpump_stopping_timeout,
            )
            self._heatpump_stop_unconfirmed = True

    def _clear_pump_control(self, sensor_values: DhwSensorValues) -> None:
        if self.dhw_pump_flow_controller.enabled():
            self.dhw_pump_flow_controller.disable()


class DhwControllerState(ControlState[DhwControlValues, DhwParameters, DhwControlMode]):
    dhw_tanks_controller: Annotated[
        TanksControllerValues,
        component_meta(component_type="tank_controller"),
    ]
    dhw_pump_flow_controller: Annotated[
        PidControllerValues, DhwControl.dhw_pump_flow_controller.values_field
    ]
    dhw_drives_flow_controller: Annotated[
        PidControllerValues, DhwControl.dhw_drives_flow_controller.values_field
    ]
    dhw_dc_flow_controller: Annotated[
        PidControllerValues, DhwControl.dhw_dc_flow_controller.values_field
    ]


class DhwAlarms(BaseAlarms[DhwSensorValues, DhwControlValues, DhwControllerState]):
    def __init__(self, time_fn: Callable[[], datetime]) -> None:
        super().__init__(time_fn)
        self._first_checked: datetime | None = None
        self._heatpump_without_flow_since: datetime | None = None
        self._compressor_running_while_off_since: datetime | None = None

    @staticmethod
    def _check_tank_temperature(
        tank_number: int,
        temperature: float,
        yard_tag: str,
        maximum: float,
        delta: float,
    ) -> str | None:
        if temperature > maximum + delta:
            return f"Tank {tank_number} temperature sensor {yard_tag} at {temperature:.1f}°C, above maximum {maximum}°C"
        return None

    @staticmethod
    def _check_tank_level(
        tank_number: int,
        level: float,
        yard_tag: str,
        maximum: float,
    ) -> str | None:
        if level > maximum:
            return f"Tank {tank_number} level sensor {yard_tag} at {level:.1f}L, above maximum {maximum}L"
        return None

    @alarm("Heatpump reading stale", severity=Severity.WARNING)
    def check_heatpump_reading_stale(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        now = self._time()
        # DHW starts with its first Sensor values: the bridge gets 30 s from there
        if self._first_checked is None:
            self._first_checked = now
        parameters = controller_state.parameters
        heatpump_used = (
            parameters.heatpump_boosting_enabled
            or parameters.heatpump_on_demand_enabled
        )
        if not heatpump_used or _heatpump_read_recently(sensor_values, now):
            return None
        age = _heatpump_reading_age(sensor_values, now)
        if age is not None:
            return f"Heatpump last read {age.total_seconds():.0f} s ago"
        running = now - self._first_checked
        if running > _HEATPUMP_READING_MAX_AGE:
            return f"Heatpump not read since DHW started {running.total_seconds():.0f} s ago"
        return None

    @alarm("Heatpump running without flow", severity=Severity.ALARM)
    def check_heatpump_running_without_flow(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        now = self._time()
        speed = _compressor_speed(sensor_values, now)
        flow = _heatpump_flow(sensor_values)
        if (
            speed is None
            or speed == 0
            or flow >= controller_state.parameters.heatpump_minimum_flow
        ):
            self._heatpump_without_flow_since = None
            return None
        if self._heatpump_without_flow_since is None:
            self._heatpump_without_flow_since = now
        duration = now - self._heatpump_without_flow_since
        if duration < _HEATPUMP_WITHOUT_FLOW_ALARM_DELAY:
            return None
        return f"Heatpump compressor at {speed:.0%} with {flow:.1f} L/min through the heatpump for {duration.total_seconds():.0f} s"

    @alarm("Heatpump compressor not stopping", severity=Severity.WARNING)
    def check_heatpump_compressor_not_stopping(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        now = self._time()
        speed = _compressor_speed(sensor_values, now)
        if control_values.dhw_heatpump.on.value or speed is None or speed == 0:
            self._compressor_running_while_off_since = None
            return None
        if self._compressor_running_while_off_since is None:
            self._compressor_running_while_off_since = now
        duration = now - self._compressor_running_while_off_since
        if (
            duration.total_seconds()
            < controller_state.parameters.heatpump_stopping_timeout
        ):
            return None
        return f"Heatpump switched off, but its compressor still at {speed:.0%} after {duration.total_seconds():.0f} s"

    @alarm("Tank in use below minimum temperature", severity=Severity.WARNING)
    def check_tank_in_use_below_minimum_temperature(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        tanks_controller = controller_state.dhw_tanks_controller
        for tank_number, state, temperature in [
            (
                1,
                tanks_controller.tank1_state.value,
                sensor_values.dhw_temperature_tank1.temperature.value,
            ),
            (
                2,
                tanks_controller.tank2_state.value,
                sensor_values.dhw_temperature_tank2.temperature.value,
            ),
            (
                3,
                tanks_controller.tank3_state.value,
                sensor_values.dhw_temperature_tank3.temperature.value,
            ),
        ]:
            if (
                TankState(state) is TankState.IN_USE
                and temperature < controller_state.parameters.minimum_tank_temperature
            ):
                reason = (
                    ""
                    if controller_state.parameters.heatpump_on_demand_enabled
                    else ", because no other tank is available"
                )
                return f"Tank {tank_number} in use at {temperature:.1f}°C, below minimum {controller_state.parameters.minimum_tank_temperature}°C{reason}"
        return None

    @alarm("Tanks in use at low level", severity=Severity.WARNING)
    def check_tanks_in_use_at_low_level(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        parameters = controller_state.parameters
        if not parameters.heatpump_on_demand_enabled:
            return None
        tanks_controller = controller_state.dhw_tanks_controller
        for tank_number, state, level in [
            (
                1,
                tanks_controller.tank1_state.value,
                sensor_values.dhw_level_tank1.level.value,
            ),
            (
                2,
                tanks_controller.tank2_state.value,
                sensor_values.dhw_level_tank2.level.value,
            ),
            (
                3,
                tanks_controller.tank3_state.value,
                sensor_values.dhw_level_tank3.level.value,
            ),
        ]:
            if (
                TankState(state) is TankState.IN_USE
                and level < parameters.minimum_tank_level
            ):
                return f"Tank {tank_number} in use at {level:.0f} L, below minimum {parameters.minimum_tank_level} L"
        return None

    @alarm("Tank 1 high temperature warning", severity=Severity.WARNING)
    def check_tank1_temperature_warning(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_temperature(
            1,
            sensor_values.dhw_temperature_tank1.temperature.value,
            DhwSensorValues.yard_tag("dhw_temperature_tank1"),
            controller_state.parameters.maximum_tank_temperature,
            2,
        )

    @alarm("Tank 2 high temperature warning", severity=Severity.WARNING)
    def check_tank2_temperature_warning(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_temperature(
            2,
            sensor_values.dhw_temperature_tank2.temperature.value,
            DhwSensorValues.yard_tag("dhw_temperature_tank2"),
            controller_state.parameters.maximum_tank_temperature,
            2,
        )

    @alarm("Tank 3 high temperature warning", severity=Severity.WARNING)
    def check_tank3_temperature_warning(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_temperature(
            3,
            sensor_values.dhw_temperature_tank3.temperature.value,
            DhwSensorValues.yard_tag("dhw_temperature_tank3"),
            controller_state.parameters.maximum_tank_temperature,
            2,
        )

    @alarm("Tank 1 high temperature alarm", severity=Severity.ALARM)
    def check_tank1_temperature_alarm(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_temperature(
            1,
            sensor_values.dhw_temperature_tank1.temperature.value,
            DhwSensorValues.yard_tag("dhw_temperature_tank1"),
            controller_state.parameters.maximum_tank_temperature,
            5,
        )

    @alarm("Tank 2 high temperature alarm", severity=Severity.ALARM)
    def check_tank2_temperature_alarm(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_temperature(
            2,
            sensor_values.dhw_temperature_tank2.temperature.value,
            DhwSensorValues.yard_tag("dhw_temperature_tank2"),
            controller_state.parameters.maximum_tank_temperature,
            5,
        )

    @alarm("Tank 3 high temperature alarm", severity=Severity.ALARM)
    def check_tank3_temperature_alarm(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_temperature(
            3,
            sensor_values.dhw_temperature_tank3.temperature.value,
            DhwSensorValues.yard_tag("dhw_temperature_tank3"),
            controller_state.parameters.maximum_tank_temperature,
            5,
        )

    @alarm("Tank 1 high level warning", severity=Severity.WARNING)
    def check_tank1_level_warning(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_level(
            1,
            sensor_values.dhw_level_tank1.level.value,
            DhwSensorValues.yard_tag("dhw_level_tank1"),
            265,
        )

    @alarm("Tank 2 high level warning", severity=Severity.WARNING)
    def check_tank2_level_warning(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_level(
            2,
            sensor_values.dhw_level_tank2.level.value,
            DhwSensorValues.yard_tag("dhw_level_tank2"),
            265,
        )

    @alarm("Tank 3 high level warning", severity=Severity.WARNING)
    def check_tank3_level_warning(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_level(
            3,
            sensor_values.dhw_level_tank3.level.value,
            DhwSensorValues.yard_tag("dhw_level_tank3"),
            265,
        )

    @alarm("Tank 1 high level alarm", severity=Severity.ALARM)
    def check_tank1_level_alarm(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_level(
            1,
            sensor_values.dhw_level_tank1.level.value,
            DhwSensorValues.yard_tag("dhw_level_tank1"),
            270,
        )

    @alarm("Tank 2 high level alarm", severity=Severity.ALARM)
    def check_tank2_level_alarm(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_level(
            2,
            sensor_values.dhw_level_tank2.level.value,
            DhwSensorValues.yard_tag("dhw_level_tank2"),
            270,
        )

    @alarm("Tank 3 high level alarm", severity=Severity.ALARM)
    def check_tank3_level_alarm(
        self,
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> str | None:
        return self._check_tank_level(
            3,
            sensor_values.dhw_level_tank3.level.value,
            DhwSensorValues.yard_tag("dhw_level_tank3"),
            270,
        )


DHW_MODULE_DESCRIPTION = ModuleDescription(
    DhwSensorValues,
    DhwControlValues,
    DhwParameters,
    DhwControl,
    DhwControllerState,
    DhwAlarms,
)

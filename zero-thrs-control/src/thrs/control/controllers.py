from collections.abc import Callable, Sequence
from datetime import datetime
from typing import TYPE_CHECKING, Any, cast

from simple_pid import PID

from thrs.control.declarations import (
    BranchLinks,
    FlowPumpLinks,
    ModeTarget,
    PidLinks,
    PumpsLinks,
    Share,
)
from thrs.control.state import ControlMode
from thrs.input_output.base import Stamped, ThrsValues
from thrs.input_output.definitions.control import Pump, Valve
from thrs.input_output.definitions.controllers import (
    PCM_ANCHOR_DWELL,
    PCM_CHARGING_DEADBAND,
    PCM_EXHAUSTED_EFFECTIVENESS,
    PCM_MAX_SAMPLE_GAP,
    PCM_MELT_MARGIN,
    PCM_MELT_TEMP,
    PCM_MIN_FLOW,
    PCM_MODULE_CAPACITY,
    PCM_MODULE_PURGE_VOLUME,
    PCM_STANDBY_LOSS,
    PCM_STATUS_DEADBAND,
    PcmChargeControllerValues,
    PcmChargeStatus,
    PcmChargingState,
    PidControllerValues,
)
from thrs.input_output.definitions.sensor import HeatTransferDevice
from thrs.input_output.definitions.units import (
    GLYCOL_20_HEAT_TRANSFER_CONVERSION,
    Celsius,
    DeltaT,
    Joule,
    Liter,
    LMin,
    Ratio,
    Seconds,
    Watt,
)
from thrs.input_output.links import ParameterLink, link_path

if TYPE_CHECKING:
    from thrs.control.controller_set import ControllerHost


class PidController[ActuatorUnit: float, MeasurementUnit: float]:
    def __init__(
        self,
        initial: ActuatorUnit,
        setpoint: MeasurementUnit | Callable[[], MeasurementUnit],
        tuning: tuple[float, float, float] | Callable[[], tuple[float, float, float]],
        time_fn: Callable[[], datetime],
        output_limits: tuple[float, float] | Callable[[], tuple[float, float]] = (0, 1),
    ) -> None:
        self._setpoint_getter = setpoint if callable(setpoint) else None
        self._tuning_getter = tuning if callable(tuning) else None
        self._output_limits_getter = output_limits if callable(output_limits) else None

        self._setpoint = setpoint() if callable(setpoint) else setpoint
        self._tuning = tuning() if callable(tuning) else tuning
        self._output_limits = (
            output_limits() if callable(output_limits) else output_limits
        )

        kp, ki, kd = self._tuning

        initial_setpoint = self._setpoint
        self._pid = PID(
            kp,
            ki,
            kd,
            setpoint=initial_setpoint,
            sample_time=None,
            output_limits=self._output_limits,
            auto_mode=False,
            time_fn=lambda: time_fn().timestamp(),
        )
        self._initial = initial
        self._pid_result: ActuatorUnit | None = None
        self._measurement: MeasurementUnit | None = None
        self._time = time_fn

    def _sync_parameters(self) -> None:
        if self._tuning_getter:
            self._tuning = self._tuning_getter()
            self._pid.tunings = self._tuning

        if self._setpoint_getter:
            self._setpoint = self._setpoint_getter()
            self._pid.setpoint = self._setpoint

        if self._output_limits_getter:
            self._output_limits = self._output_limits_getter()
            self._pid.output_limits = self._output_limits

    def enabled(self) -> bool:
        return self._pid.auto_mode

    def enable(self) -> None:
        if self._pid.auto_mode:
            raise RuntimeError("PID is already enabled")
        self._pid.auto_mode = True

    def disable(self) -> None:
        if not self._pid.auto_mode:
            raise RuntimeError("PID is already disabled")
        self._pid.auto_mode = False

    @property
    def setpoint(self) -> MeasurementUnit:
        return cast(MeasurementUnit, self._pid.setpoint)

    @setpoint.setter
    def setpoint(self, value: MeasurementUnit) -> None:
        self._pid.setpoint = value

    def __call__(self, measurement: MeasurementUnit | None) -> ActuatorUnit:
        self._sync_parameters()
        self._measurement = measurement

        if measurement is None:
            self._pid_result = None
        else:
            self._pid_result = cast(ActuatorUnit | None, self._pid(measurement))
        return (
            self._pid_result if self._pid_result is not None else self._initial
        )  # TODO: is returning self._initial desireable? Perhaps better return either None or last value. Better handled in the control than in here..

    @property
    def error(self) -> MeasurementUnit | None:
        return cast(MeasurementUnit | None, self._pid._last_error)  # pyrefly: ignore[missing-attribute]

    def values(self) -> PidControllerValues:
        self._sync_parameters()
        timestamp = self._time()
        return PidControllerValues(
            target=Stamped(value=self.setpoint, timestamp=timestamp),
            measurement=Stamped(value=self._measurement, timestamp=timestamp),
            output=Stamped(value=self._pid_result, timestamp=timestamp),
            error=Stamped(value=self.error, timestamp=timestamp),
            enabled=Stamped(value=self.enabled(), timestamp=timestamp),
            tuning=Stamped(value=self._tuning, timestamp=timestamp),
            components=Stamped(value=self._pid.components, timestamp=timestamp),
        )


def _parameter[Parameters, T](
    link: ParameterLink[Parameters, T], host: ControllerHost[Any, Parameters]
) -> Callable[[], T]:
    def read() -> T:
        return link(host._parameters)

    return read


def _output_limits[Parameters](
    limits: tuple[
        ParameterLink[Parameters, float] | float,
        ParameterLink[Parameters, float] | float,
    ],
    host: ControllerHost[Any, Parameters],
) -> tuple[float, float] | Callable[[], tuple[float, float]]:
    """Fixed limits as they are, or a getter where one follows a Parameter."""
    lowest, highest = limits
    if not callable(lowest) and not callable(highest):
        return lowest, highest

    def read() -> tuple[float, float]:
        return (
            lowest(host._parameters) if callable(lowest) else lowest,
            highest(host._parameters) if callable(highest) else highest,
        )

    return read


def _component(values: object, path: str) -> Any:
    """The component holding the field at `path`, such as the Valve of `x.setpoint`."""
    component = values
    for name in path.split(".")[:-1]:
        component = getattr(component, name)
    return component


class PumpSelector[ControlValues: ThrsValues]:
    """Picks which of its pumps runs, each in turn.

    `activate` switches on the pump after the one used last, the first at the start,
    and `deactivate` switches it off.
    """

    def __init__(
        self,
        links: PumpsLinks[ControlValues],
        host: ControllerHost[ControlValues, Any],
    ) -> None:
        """The selector over the pumps `links` names, none running yet."""
        self._pumps: list[Pump] = [
            _component(host._current_values, link_path(dutypoint))
            for dutypoint in links.dutypoints
        ]
        self._time = host._time
        self._last_index: int | None = None
        self._active: Pump | None = None

    @property
    def active_pump(self) -> Pump | None:
        return self._active

    def activate(self) -> None:
        if self._active is not None:
            raise Warning("A pump was already active upon selecting")
        index = 0 if self._last_index is None else self._last_index + 1
        self._last_index = index % len(self._pumps)
        self._active = self._pumps[self._last_index]
        self._active.on = Stamped(value=True, timestamp=self._time())

    def deactivate(self) -> None:
        if self._active is None:
            raise Warning("No pump active when deactivating")
        self._active.on = Stamped(value=False, timestamp=self._time())
        self._active = None


class LinkedPidController[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
    Mode: ControlMode,
](PidController[float, float]):
    """A PID controller that reads its measurement and writes its actuator itself."""

    def __init__(
        self,
        links: PidLinks[SensorValues, ControlValues, Parameters, Mode]
        | BranchLinks[SensorValues, ControlValues, Parameters],
        host: ControllerHost[ControlValues, Parameters, Mode],
        *,
        feeds: LinkedPidController[SensorValues, ControlValues, Parameters, Any]
        | None = None,
        pumps: PumpSelector[ControlValues] | None = None,
    ) -> None:
        """The controller of `host`, starting from its actuator's current value.

        Its Target follows its target Parameter, or the one picked by the
        host's Control mode. Declared without a target, its Target starts at 0
        and the control sets it. Declared on pumps, it drives the one `pumps`,
        the selector its set built for them, has running, starting from the
        first pump's dutypoint. Declared to feed a flow balance branch, it sets
        the Target of `feeds`, the controller its set built for that branch, and
        starts from its lowest output. Its output limits that follow a Parameter
        are read on every tick. Declared as a branch, it follows its one target
        Parameter, or its flow balance or distribution sets its Target, and it
        measures its flow or the sum of its flows.
        """
        target: Callable[[], float] | None
        if isinstance(links, PidLinks):
            declared = links.target
            if declared is None:
                target = None
            elif isinstance(declared, ModeTarget):
                pick = declared.pick

                def target() -> float:
                    return pick(host._parameters, host.mode)

            else:
                target = _parameter(declared, host)
            output_limits = _output_limits(links.output_limits, host)
        else:
            targets = links.target
            target = (
                _parameter(targets[0], host)
                if not isinstance(targets, Share) and len(targets) == 1
                else None
            )
            output_limits = (0, 1)
        actuator = links.actuator
        if isinstance(actuator, BranchLinks):
            if feeds is None:
                raise ValueError("A controller feeding a branch is built by its set")
            branch = feeds
            initial, _ = output_limits() if callable(output_limits) else output_limits

            def write(output: float) -> None:
                branch.setpoint = output

        elif isinstance(actuator, PumpsLinks):
            if pumps is None:
                raise ValueError("A controller on pumps is built by its set")
            selector = pumps

            def write(output: float) -> None:
                pump = selector.active_pump
                if pump is None:
                    raise Warning("No pump active to drive")
                pump.dutypoint = Stamped(value=output, timestamp=host._time())

            initial = actuator.dutypoints[0](host._current_values).value
        else:
            path = link_path(actuator)
            component = _component(host._current_values, path)
            field = path.rsplit(".", 1)[-1]

            def write(output: float) -> None:
                setattr(component, field, Stamped(value=output, timestamp=host._time()))

            initial = actuator(host._current_values).value
        super().__init__(
            initial=initial,
            setpoint=0.0 if target is None else target,
            tuning=_parameter(links.tuning, host),
            time_fn=host._time,
            output_limits=output_limits,
        )
        self._links = links
        self.write = write

    def set_active(self, active: bool) -> None:
        """Enables the controller while `active`, disables it otherwise."""
        if active and not self.enabled():
            self.enable()
        elif not active and self.enabled():
            self.disable()

    def step(self, sensor_values: SensorValues) -> None:
        """Sets the actuator to the output for this tick's measurement."""
        measurement = self._links.measurement
        self.write(
            self(
                measurement(sensor_values).value
                if callable(measurement)
                else sum(flow(sensor_values).value for flow in measurement.flows)
            )
        )


class FlowPumpController[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
](PidController[Ratio, LMin]):
    """The PID controller the flow balance drives its running pump with."""

    def __init__(
        self,
        links: FlowPumpLinks[SensorValues, ControlValues, Parameters],
        host: ControllerHost[ControlValues, Parameters],
        *,
        pumps: PumpSelector[ControlValues],
    ) -> None:
        """The controller on `pumps`, starting from the first pump's dutypoint."""
        super().__init__(
            initial=links.actuator.dutypoints[0](host._current_values).value,
            setpoint=0.0,
            tuning=_parameter(links.tuning, host),
            time_fn=host._time,
            output_limits=links.output_limits,
        )
        self._pumps = pumps

    @property
    def active_pump(self) -> Pump | None:
        return self._pumps.active_pump


class FlowBalanceController[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
]:
    """Balances the flows of its branches, each measuring a flow or the sum of several."""

    def __init__(
        self,
        branches: Sequence[
            tuple[
                BranchLinks[SensorValues, ControlValues, Parameters],
                LinkedPidController[SensorValues, ControlValues, Parameters, Any],
            ]
        ],
        time_fn: Callable[[], datetime],
        pump: FlowPumpController[SensorValues, ControlValues, Parameters] | None = None,
    ) -> None:
        """A balance over `branches`, each declaration with the controller built for it."""
        self._measurements = [links.measurement for links, _ in branches]
        self._branches = [branch for _, branch in branches]
        self._pump_controller = pump
        self._time = time_fn

    def disable(self) -> None:
        for branch in self._branches:
            if branch.enabled():
                branch.disable()
        if self._pump_controller is not None:
            self._pump_controller.disable()

    def enable(self) -> None:
        """Enables its pump controller; each branch is enabled by its `set_active`."""
        if self._pump_controller is not None:
            self._pump_controller.enable()

    @property
    def enabled(self) -> bool:
        return any(branch.enabled() for branch in self._branches) or (
            self._pump_controller is not None and self._pump_controller.enabled()
        )

    def set_setpoint(self, setpoint: LMin) -> None:
        for branch in self._branches:
            branch.setpoint = setpoint

    def flows(self, sensor_values: SensorValues) -> list[LMin]:
        """Each branch's flow this tick: the flow it measures, or their sum."""
        return [
            measurement(sensor_values).value
            if callable(measurement)
            else sum(flow(sensor_values).value for flow in measurement.flows)
            for measurement in self._measurements
        ]

    def step(self, sensor_values: SensorValues) -> None:
        """Balances the branches' flows on this tick's measurements, while enabled.

        It drives the running pump through its pump controller.
        """
        if not self.enabled:
            return

        flows = self.flows(sensor_values)
        outputs = [
            branch(flow) for branch, flow in zip(self._branches, flows, strict=True)
        ]
        offset = 1 - max(outputs)
        for output, branch in zip(outputs, self._branches, strict=True):
            branch.write(output + offset if branch.enabled() else Valve.CLOSED)
        pump = self._pump_controller
        if pump is not None and pump.active_pump is not None:
            pump.setpoint = sum(
                branch.setpoint for branch in self._branches if branch.enabled()
            )
            pump.active_pump.dutypoint = Stamped(
                value=pump(sum(flows)), timestamp=self._time()
            )


class FlowDistributionController[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
]:
    """Shares the total flow over the active branches by their ratio Parameters.

    The branch without a ratio Parameter takes the rest; its declaration
    checks that exactly one branch has none.
    """

    def __init__(
        self,
        branches: list[
            tuple[
                BranchLinks[SensorValues, ControlValues, Parameters],
                LinkedPidController[SensorValues, ControlValues, Parameters, Any],
            ]
        ],
        host: ControllerHost[ControlValues, Parameters],
    ) -> None:
        """A distribution over `branches`, each declaration with its controller."""
        self._flow_balance_controller = FlowBalanceController(branches, host._time)
        shares = [
            (branch, links.target.ratio if isinstance(links.target, Share) else None)
            for links, branch in branches
        ]
        self._ratios = [
            (branch, None if ratio is None else _parameter(ratio, host))
            for branch, ratio in shares
        ]

    def step(self, sensor_values: SensorValues) -> None:
        """Distributes the total flow on this tick's measurements."""
        ratios = {
            branch: None if ratio is None else ratio()
            for branch, ratio in self._ratios
            if branch.enabled()
        }
        rest = 1 - sum(ratio for ratio in ratios.values() if ratio is not None)
        total_flow = sum(self._flow_balance_controller.flows(sensor_values))
        # Inactive valves have their PID disabled, so their 0 setpoint is never used
        for branch, _ in self._ratios:
            ratio = ratios.get(branch, 0.0)
            branch.setpoint = total_flow * (rest if ratio is None else ratio)
        self._flow_balance_controller.step(sensor_values)


class _OldFlowBalanceController:
    def __init__(
        self,
        valves: list[Valve],
        valve_controllers: list[PidController[Ratio, LMin]],
        time_fn: Callable[[], datetime],
        pump: Pump | None = None,
        pump_controller: PidController[Ratio, LMin] | None = None,
    ) -> None:
        self._valve_controllers = valve_controllers
        self._pump_controller = pump_controller
        self._valves = valves
        self._pump = pump
        self._time = time_fn

    def disable(self) -> None:
        for controller in self._valve_controllers:
            if controller.enabled():
                controller.disable()
        if self._pump_controller is not None:
            self._pump_controller.disable()

    def enable(self, actives: list[bool]) -> None:
        self.set_active_valves(actives)
        if self._pump_controller is not None:
            self._pump_controller.enable()

    @property
    def enabled(self) -> bool:
        return any(controller.enabled() for controller in self._valve_controllers) or (
            self._pump_controller is not None and self._pump_controller.enabled()
        )

    def set_active_valves(self, actives: list[bool]) -> None:
        if len(actives) != len(self._valve_controllers):
            raise ValueError("Actives length must match valves length")
        for controller, active in zip(self._valve_controllers, actives, strict=False):
            if not controller.enabled() and active:
                controller.enable()
            elif controller.enabled() and not active:
                controller.disable()

    def set_pump(self, pump: Pump | None) -> None:
        self._pump = pump

    def get_active_valves(self) -> list[bool]:
        return [controller.enabled() for controller in self._valve_controllers]

    def set_setpoint(self, setpoint: LMin) -> None:
        for controller in self._valve_controllers:
            controller.setpoint = setpoint

    def set_setpoints(self, setpoints: list[LMin]) -> None:
        if len(setpoints) != len(self._valve_controllers):
            raise ValueError("Setpoints length must match valves length")

        for controller, setpoint in zip(
            self._valve_controllers, setpoints, strict=False
        ):
            controller.setpoint = setpoint

    def get_setpoints(self) -> list[LMin]:
        return [controller.setpoint for controller in self._valve_controllers]

    def __call__(self, measurements: list[LMin]) -> None:
        if not self.enabled:
            return

        if len(measurements) != len(self._valve_controllers):
            raise ValueError("Measurements length must match valves length")
        controller_values = [
            controller(measurement)
            for controller, measurement in zip(
                self._valve_controllers, measurements, strict=False
            )
        ]
        offset = 1 - max(*controller_values)
        for value, controller, valve in zip(
            controller_values, self._valve_controllers, self._valves, strict=False
        ):
            if controller.enabled():
                valve.setpoint = Stamped(value=value + offset, timestamp=self._time())
            else:
                valve.setpoint = Stamped(value=Valve.CLOSED, timestamp=self._time())
        if self._pump is not None and self._pump_controller is not None:
            self._pump_controller.setpoint = sum(
                [
                    setpoint * active
                    for setpoint, active in zip(
                        self.get_setpoints(), self.get_active_valves(), strict=False
                    )
                ]
            )
            self._pump.dutypoint = Stamped(
                value=self._pump_controller(sum(measurements)),
                timestamp=self._time(),
            )


class _OldFlowDistributionController:
    def __init__(
        self,
        valves: list[Valve],
        valve_controllers: list[PidController[Ratio, LMin]],
        time_fn: Callable[[], datetime],
    ) -> None:
        self._flow_balance_controller = _OldFlowBalanceController(
            valves, valve_controllers, time_fn
        )
        self._ratios: list[Ratio | None] = [None] * len(valve_controllers)

    def set_active_valves(self, actives: list[bool]) -> None:
        self._flow_balance_controller.set_active_valves(actives)

    def set_ratios(self, ratios: list[Ratio | None]) -> None:
        if len(ratios) != (len(self._flow_balance_controller._valve_controllers)):
            raise ValueError("Ratios length must be valves length")
        if sum(ratio for ratio in ratios if ratio is not None) != 1.0:
            raise ValueError("Ratios must sum to 1.0")

        self._ratios = ratios

    def __call__(self, measurements: list[LMin]) -> None:
        if len(measurements) != len(self._flow_balance_controller._valve_controllers):
            raise ValueError("Measurements length must match valves length")
        if any(
            (
                True
                for ratio, active in zip(
                    self._ratios,
                    self._flow_balance_controller.get_active_valves(),
                    strict=False,
                )
                if (ratio is None and active) or (ratio is not None and not active)
            )
        ):
            raise ValueError(
                "Ratios must be set for active valves and None for inactive valves"
            )

        total_flow = sum(measurements)
        # Inactive valves have their PID disabled, so their 0 setpoint is never used
        setpoints = [total_flow * (ratio or 0.0) for ratio in self._ratios]
        self._flow_balance_controller.set_setpoints(setpoints)
        self._flow_balance_controller(measurements)


class PcmChargeController:
    """Estimates the energy stored in one PCM module and its FULL/EMPTY charge status.

    The energy is integrated from the heat of each circuit through the module, plus
    `heating_power` while `heating` is set, minus PCM_STANDBY_LOSS while nothing flows.
    It is None until the first anchor. A module is anchored full (empty) when, with the
    inlet more than PCM_MELT_MARGIN above (below) PCM_MELT_TEMP,

        |T_out - T_in| / |T_in - PCM_MELT_TEMP| < PCM_EXHAUSTED_EFFECTIVENESS

    holds for PCM_ANCHOR_DWELL. While the PCM melts or freezes it stays at
    PCM_MELT_TEMP, which pulls the outlet towards it and keeps this effectiveness high.
    Once the latent heat is used up, the PCM moves towards the inlet temperature and
    the effectiveness drops to zero. Circuits anchoring in opposite directions cancel.

    The sensors sit in the pipework, so a circuit only counts once its purge volume has
    passed since flow started and all its readings are known. Pass circuits in the order
    of `purge_volumes`.

    `charge_status` starts UNKNOWN and is set to FULL/EMPTY by an anchor. Once FULL (EMPTY), it moves
    to INTERMEDIATE once the *measured* heat moved through the circuits since the anchor
    -- excluding the modelled standby loss -- exceeds PCM_STATUS_DEADBAND out (in).
    """

    def __init__(
        self,
        time_fn: Callable[[], datetime],
        purge_volumes: Sequence[Liter] = (PCM_MODULE_PURGE_VOLUME,),
        capacity: Joule = PCM_MODULE_CAPACITY,
        heating_power: Watt = 0.0,
    ) -> None:
        self._time = time_fn
        self._capacity = capacity
        self._heating_power = heating_power
        self._purge_volumes = tuple(purge_volumes)
        self._purged = [0.0] * len(self._purge_volumes)
        self._energy: Joule | None = None
        self._charging_state = PcmChargingState.IDLE
        self._previous: datetime | None = None
        self._full_since: datetime | None = None
        self._empty_since: datetime | None = None
        self._charge_status = PcmChargeStatus.UNKNOWN
        self._net_since_anchor: Joule = 0.0

    def __call__(
        self, *heat_transfer_devices: HeatTransferDevice, heating: bool = False
    ) -> None:
        if len(heat_transfer_devices) != len(self._purge_volumes):
            raise ValueError("Devices length must match purge volumes length")

        timestamp = min(device.heat.timestamp for device in heat_transfer_devices)
        previous, self._previous = self._previous, timestamp
        interval = (timestamp - previous).total_seconds() if previous else 0.0

        self._charging_state = self._state(heat_transfer_devices, heating)

        if not 0 < interval <= PCM_MAX_SAMPLE_GAP:
            self._purged = [0.0] * len(self._purge_volumes)
            self._full_since = None
            self._empty_since = None
            return

        settled = [
            self._settle(index, device, interval)
            for index, device in enumerate(heat_transfer_devices)
        ]
        self._integrate(heat_transfer_devices, settled, heating, interval)
        self._anchor(heat_transfer_devices, settled, heating, interval, timestamp)

    def _state(
        self, heat_transfer_devices: Sequence[HeatTransferDevice], heating: bool
    ) -> PcmChargingState:
        heat = sum(
            device.heat.value
            for device in heat_transfer_devices
            if device.heat.value is not None and self._flowing(device)
        ) - (self._heating_power if heating else 0.0)

        if heat < -PCM_CHARGING_DEADBAND:
            return PcmChargingState.CHARGING
        if heat > PCM_CHARGING_DEADBAND:
            return PcmChargingState.DISCHARGING
        return PcmChargingState.IDLE

    def _settle(
        self, index: int, heat_transfer_device: HeatTransferDevice, interval: Seconds
    ) -> bool:
        flow = heat_transfer_device.flow.value
        if (
            flow is None
            or flow < PCM_MIN_FLOW
            or heat_transfer_device.heat.value is None
            or heat_transfer_device.delta_t.value is None
            or heat_transfer_device.temperature_supply.value is None
        ):
            self._purged[index] = 0.0
            return False

        self._purged[index] += flow * interval / 60
        return self._purged[index] >= self._purge_volumes[index]

    @staticmethod
    def _measured_heat(
        heat_transfer_devices: Sequence[HeatTransferDevice], settled: Sequence[bool]
    ) -> Watt | None:
        """Net heat into the module from settled circuits this tick, or None if none are settled."""
        heats = [
            device.heat.value
            for device, ready in zip(heat_transfer_devices, settled, strict=True)
            if ready and device.heat.value is not None
        ]
        return -sum(heats) if heats else None

    def _integrate(
        self,
        heat_transfer_devices: Sequence[HeatTransferDevice],
        settled: Sequence[bool],
        heating: bool,
        interval: Seconds,
    ) -> None:
        if self._energy is None:
            return

        measured = self._measured_heat(heat_transfer_devices, settled)
        if measured is not None:
            power = measured
        elif any(
            device.flow.value is None or self._flowing(device)
            for device in heat_transfer_devices
        ):
            power = 0.0
        else:
            power = -PCM_STANDBY_LOSS

        if heating:
            power += self._heating_power

        self._energy = min(max(self._energy + power * interval, 0.0), self._capacity)

    def _anchor(
        self,
        heat_transfer_devices: Sequence[HeatTransferDevice],
        settled: Sequence[bool],
        heating: bool,
        interval: Seconds,
        timestamp: datetime,
    ) -> None:
        drives = [
            self._exhausted_drive(device)
            for device, ready in zip(heat_transfer_devices, settled, strict=True)
            if ready
        ]
        full = any(drive is not None and drive > 0 for drive in drives)
        empty = any(drive is not None and drive < 0 for drive in drives)
        if full and empty:
            full = empty = False

        self._full_since = (self._full_since or timestamp) if full else None
        self._empty_since = (self._empty_since or timestamp) if empty else None

        anchored_full = self._held(self._full_since, timestamp)
        anchored_empty = self._held(self._empty_since, timestamp)

        if anchored_full:
            self._energy = self._capacity
        elif anchored_empty:
            self._energy = 0.0

        self._update_charge_status(
            heat_transfer_devices,
            settled,
            heating,
            interval,
            anchored_full,
            anchored_empty,
        )

    def _update_charge_status(
        self,
        heat_transfer_devices: Sequence[HeatTransferDevice],
        settled: Sequence[bool],
        heating: bool,
        interval: Seconds,
        anchored_full: bool,
        anchored_empty: bool,
    ) -> None:
        if anchored_full:
            self._charge_status = PcmChargeStatus.FULL
            self._net_since_anchor = 0.0
            return
        if anchored_empty:
            self._charge_status = PcmChargeStatus.EMPTY
            self._net_since_anchor = 0.0
            return

        if self._charge_status not in (PcmChargeStatus.FULL, PcmChargeStatus.EMPTY):
            return

        measured = self._measured_heat(heat_transfer_devices, settled) or 0.0
        power = measured + (self._heating_power if heating else 0.0)
        self._net_since_anchor += power * interval

        if (
            self._charge_status is PcmChargeStatus.FULL
            and self._net_since_anchor < -PCM_STATUS_DEADBAND
        ) or (
            self._charge_status is PcmChargeStatus.EMPTY
            and self._net_since_anchor > PCM_STATUS_DEADBAND
        ):
            self._charge_status = PcmChargeStatus.INTERMEDIATE

    @staticmethod
    def _flowing(heat_transfer_device: HeatTransferDevice) -> bool:
        flow = heat_transfer_device.flow.value
        return flow is not None and flow >= PCM_MIN_FLOW

    @staticmethod
    def _exhausted_drive(heat_transfer_device: HeatTransferDevice) -> DeltaT | None:
        """T_in - PCM_MELT_TEMP if the circuit shows no phase change left, else None."""
        inlet = heat_transfer_device.temperature_supply.value
        delta_t = heat_transfer_device.delta_t.value
        if inlet is None or delta_t is None:
            return None

        drive = inlet - PCM_MELT_TEMP
        if abs(drive) <= PCM_MELT_MARGIN:
            return None
        if abs(delta_t) >= PCM_EXHAUSTED_EFFECTIVENESS * abs(drive):
            return None
        return drive

    @staticmethod
    def _held(since: datetime | None, timestamp: datetime) -> bool:
        return (
            since is not None
            and (timestamp - since).total_seconds() >= PCM_ANCHOR_DWELL
        )

    @staticmethod
    def minimum_charging_temperature(flow: LMin) -> Celsius:
        """Lowest inlet at which a module charged at `flow` can anchor full.

        The inlet must clear the melt margin, and the heat at the anchoring
        effectiveness must stay above the deadband, or the module stops reading
        CHARGING before it anchors.
        """
        deadband_drive = PCM_CHARGING_DEADBAND / (
            flow * GLYCOL_20_HEAT_TRANSFER_CONVERSION * PCM_EXHAUSTED_EFFECTIVENESS
        )
        return PCM_MELT_TEMP + max(PCM_MELT_MARGIN, deadband_drive)

    @property
    def charge(self) -> Ratio | None:
        return None if self._energy is None else self._energy / self._capacity

    @property
    def charge_status(self) -> PcmChargeStatus:
        return self._charge_status

    @property
    def charging_state(self) -> PcmChargingState:
        return self._charging_state

    def values(self) -> PcmChargeControllerValues:
        timestamp = self._time()
        return PcmChargeControllerValues(
            charge=Stamped(value=self.charge, timestamp=timestamp),
            energy=Stamped(value=self._energy, timestamp=timestamp),
            charge_status=Stamped(value=self._charge_status, timestamp=timestamp),
            charging_state=Stamped(value=self._charging_state, timestamp=timestamp),
        )

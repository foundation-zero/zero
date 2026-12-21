from collections.abc import Callable, Sequence
from datetime import datetime
from typing import TYPE_CHECKING, Any, cast

from simple_pid import PID

from thrs.control.declarations import (
    BranchLinks,
    Computed,
    FlowPumpLinks,
    ModeTarget,
    OutputLimit,
    PcmChargeLinks,
    PidLinks,
    PumpsLinks,
    Share,
)
from thrs.control.modules.pcm.io import PcmControlValues, PcmSensorValues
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
    LMin,
    Ratio,
    Seconds,
    Tuning,
    Watt,
)
from thrs.input_output.links import ParameterLink, link_path

if TYPE_CHECKING:
    from thrs.control.controller_set import ControllerHost


class _BasePidController[Parameters]:
    """A PID controller tuned by a Parameter of its host, on its host's clock."""

    def __init__(
        self,
        tuning: ParameterLink[Parameters, Tuning],
        host: ControllerHost[Any, Parameters],
        *,
        initial: float,
        start_from: Callable[[], float],
        target: Callable[[], float] | None,
        output_limits: tuple[float, float] | Callable[[], tuple[float, float]] = (0, 1),
    ) -> None:
        """A disabled controller, its output `initial` until it has one.

        Enabling starts it from `start_from`, the value its actuator has then.
        Its Target follows `target`, or without it starts at 0 and the control
        sets it. Its tuning, and its output limits where they are a getter, are
        read on every tick.
        """
        self._start_from = start_from
        self._tuning = _parameter(tuning, host)
        self._target = target
        self._output_limits = output_limits if callable(output_limits) else None
        time_fn = host._time
        kp, ki, kd = self._tuning()
        self._pid = PID(
            kp,
            ki,
            kd,
            setpoint=0.0 if target is None else target(),
            sample_time=None,
            output_limits=output_limits() if callable(output_limits) else output_limits,
            auto_mode=False,
            time_fn=lambda: time_fn().timestamp(),
        )
        self._initial = initial
        self._pid_result: float | None = None
        self._measurement: float | None = None
        self._time = time_fn

    def _sync_parameters(self) -> None:
        self._pid.tunings = self._tuning()
        if self._target is not None:
            self._pid.setpoint = self._target()
        if self._output_limits is not None:
            self._pid.output_limits = self._output_limits()

    def enabled(self) -> bool:
        return self._pid.auto_mode

    def enable(self) -> None:
        if self._pid.auto_mode:
            raise RuntimeError("PID is already enabled")
        self._sync_parameters()
        self._pid.set_auto_mode(True, last_output=self._start_from())

    def disable(self) -> None:
        if not self._pid.auto_mode:
            raise RuntimeError("PID is already disabled")
        self._pid.auto_mode = False

    @property
    def setpoint(self) -> float:
        return self._pid.setpoint

    @setpoint.setter
    def setpoint(self, value: float) -> None:
        self._pid.setpoint = value

    def __call__(self, measurement: float | None) -> float:
        self._sync_parameters()
        self._measurement = measurement

        if measurement is None:
            self._pid_result = None
        else:
            self._pid_result = self._pid(measurement)
        return (
            self._pid_result if self._pid_result is not None else self._initial
        )  # TODO: is returning self._initial desireable? Perhaps better return either None or last value. Better handled in the control than in here..

    @property
    def error(self) -> float | None:
        return cast(float | None, self._pid._last_error)  # pyrefly: ignore[missing-attribute]

    def values(self) -> PidControllerValues:
        self._sync_parameters()
        timestamp = self._time()
        return PidControllerValues(
            target=Stamped(value=self.setpoint, timestamp=timestamp),
            measurement=Stamped(value=self._measurement, timestamp=timestamp),
            output=Stamped(value=self._pid_result, timestamp=timestamp),
            error=Stamped(value=self.error, timestamp=timestamp),
            enabled=Stamped(value=self.enabled(), timestamp=timestamp),
            tuning=Stamped(value=self._pid.tunings, timestamp=timestamp),
            components=Stamped(value=self._pid.components, timestamp=timestamp),
        )


def _parameter[Parameters, T](
    link: ParameterLink[Parameters, T], host: ControllerHost[Any, Parameters]
) -> Callable[[], T]:
    def read() -> T:
        return link(host._parameters)

    return read


def _output_limits[Parameters: ThrsValues, Mode: ControlMode](
    limits: tuple[OutputLimit[Parameters, Mode], OutputLimit[Parameters, Mode]],
    host: ControllerHost[Any, Parameters, Mode],
) -> tuple[float, float] | Callable[[], tuple[float, float]]:
    """Fixed limits as they are, or a getter where one follows a Parameter."""
    lowest, highest = limits
    if isinstance(lowest, float | int) and isinstance(highest, float | int):
        return lowest, highest

    def read(limit: OutputLimit[Parameters, Mode]) -> float:
        if isinstance(limit, ModeTarget):
            return limit.pick(host._parameters, host.mode)
        if callable(limit):
            return limit(host._parameters)
        return limit

    return lambda: (read(lowest), read(highest))


def _component(values: object, path: str) -> Any:
    """The component holding the field at `path`, such as the Valve of `x.setpoint`."""
    component = values
    for name in path.split(".")[:-1]:
        component = getattr(component, name)
    return component


class PumpSelector[ControlValues: ThrsValues]:
    """Picks which of its pumps runs, each in turn.

    `activate` switches on the pump after the one used last, the first at the start,
    and stops the others; `deactivate` switches it off.
    """

    def __init__(
        self,
        links: PumpsLinks[ControlValues],
        host: ControllerHost[ControlValues, Any],
    ) -> None:
        """The selector over the pumps `links` names, none active yet.

        The last pump the starting values have running is the next to be activated.
        """
        self._pumps: list[Pump] = [
            _component(host._current_values, link_path(dutypoint))
            for dutypoint in links.dutypoints
        ]
        self._time = host._time
        running = [index for index, pump in enumerate(self._pumps) if pump.on.value]
        self._last_index: int | None = (
            (running[-1] - 1) % len(self._pumps) if running else None
        )
        self._active: Pump | None = None

    @property
    def active_pump(self) -> Pump | None:
        return self._active

    def _next_index(self) -> int:
        return (
            0 if self._last_index is None else (self._last_index + 1) % len(self._pumps)
        )

    def activate(self) -> None:
        if self._active is not None:
            raise Warning("A pump was already active upon selecting")
        self._last_index = self._next_index()
        self._active = self._pumps[self._last_index]
        self.stop(keeping=self._active)
        self._active.start(self._time())

    def deactivate(self) -> None:
        if self._active is None:
            raise Warning("No pump active when deactivating")
        self._active.stop(self._time())
        self._active = None

    def stop(self, keeping: Pump | None = None) -> None:
        """Stops every pump but `keeping`, which stays active if it was."""
        for pump in self._pumps:
            if pump is not keeping:
                pump.stop(self._time())
        if self._active is not keeping:
            self._active = None

    def dutypoint(self) -> float:
        """The duty point of the running pump, or of the pump that runs next.

        A controller driving the pumps starts from it.
        """
        pump = self._pumps[self._next_index()] if self._active is None else self._active
        return pump.dutypoint.value


class PidController[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
    Mode: ControlMode,
](_BasePidController[Parameters]):
    """A PID controller that reads its measurement and writes its actuator itself."""

    def __init__(
        self,
        links: PidLinks[SensorValues, ControlValues, Parameters, Mode]
        | BranchLinks[SensorValues, ControlValues, Parameters],
        host: ControllerHost[ControlValues, Parameters, Mode],
        *,
        feeds: PidController[SensorValues, ControlValues, Parameters, Any]
        | None = None,
        pumps: PumpSelector[ControlValues] | None = None,
    ) -> None:
        """The controller of `host`, starting from its actuator's current value.

        Its Target follows its target Parameter, or the one picked by the
        host's Control mode. Declared with a computed target, its Target starts
        at 0 and the control sets it. Declared on pumps, it drives the one
        `pumps`, the selector its set built for them, has running, starting
        from the first pump's dutypoint. Declared to feed a flow balance branch,
        it sets the Target of `feeds`, the controller its set built for that
        branch, and starts from its lowest output. Declared as a branch, it
        follows its one target Parameter, or its flow balance or distribution
        sets its Target, and it measures its flow or the sum of its flows.
        """
        target: Callable[[], float] | None
        if isinstance(links, PidLinks):
            declared = links.target
            if isinstance(declared, Computed):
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
            output_limits = _output_limits(links.output_limits, host)
        actuator = links.actuator
        if isinstance(actuator, BranchLinks):
            if feeds is None:
                raise ValueError("A controller feeding a branch is built by its set")
            branch = feeds
            initial, _ = output_limits() if callable(output_limits) else output_limits

            def write(output: float) -> None:
                branch.setpoint = output

            def start_from() -> float:
                return branch.setpoint

        elif isinstance(actuator, PumpsLinks):
            if pumps is None:
                raise ValueError("A controller on pumps is built by its set")
            selector = pumps

            def write(output: float) -> None:
                pump = selector.active_pump
                if pump is None:
                    raise Warning("No pump active to drive")
                pump.dutypoint = Stamped(value=output, timestamp=host._time())

            start_from = selector.dutypoint
            initial = actuator.dutypoints[0](host._current_values).value
        else:
            path = link_path(actuator)
            component = _component(host._current_values, path)
            field = path.rsplit(".", 1)[-1]

            def write(output: float) -> None:
                setattr(component, field, Stamped(value=output, timestamp=host._time()))

            def start_from() -> float:
                return actuator(host._current_values).value

            initial = actuator(host._current_values).value
        super().__init__(
            links.tuning,
            host,
            initial=initial,
            start_from=start_from,
            target=target,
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
        """Sets the actuator to the output for this tick's measurement, while enabled."""
        if not self.enabled():
            return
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
](_BasePidController[Parameters]):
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
            links.tuning,
            host,
            initial=links.actuator.dutypoints[0](host._current_values).value,
            start_from=pumps.dutypoint,
            target=None,
            output_limits=_output_limits(links.output_limits, host),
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
    """Balances the flows of its branches, each measuring the sum of its flows."""

    def __init__(
        self,
        branches: Sequence[
            tuple[
                BranchLinks[SensorValues, ControlValues, Parameters],
                PidController[SensorValues, ControlValues, Parameters, Any],
            ]
        ],
        time_fn: Callable[[], datetime],
        pump: FlowPumpController[SensorValues, ControlValues, Parameters] | None = None,
        inactive_opening: Callable[[], float] = lambda: Valve.CLOSED,
    ) -> None:
        """A balance over `branches`, each declaration with the controller built for it.

        An inactive branch's valve sits at `inactive_opening`.
        """
        self._measurements = [links.measurement for links, _ in branches]
        self._branches = [branch for _, branch in branches]
        self._pump_controller = pump
        self._inactive_opening = inactive_opening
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
        # A disabled branch holds a stale output.
        offset = 1 - max(
            (
                output
                for output, branch in zip(outputs, self._branches, strict=True)
                if branch.enabled()
            ),
            default=1,
        )
        for output, branch in zip(outputs, self._branches, strict=True):
            branch.write(
                output + offset if branch.enabled() else self._inactive_opening()
            )
        pump = self._pump_controller
        if pump is not None and pump.active_pump is not None:
            pump.setpoint = sum(
                branch.setpoint for branch in self._branches if branch.enabled()
            )
            active_flow = sum(
                flow
                for flow, branch in zip(flows, self._branches, strict=True)
                if branch.enabled()
            )
            pump.active_pump.dutypoint = Stamped(
                value=pump(active_flow), timestamp=self._time()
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
                PidController[SensorValues, ControlValues, Parameters, Any],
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
    passed since flow started and all its readings are known.

    `charge_status` starts UNKNOWN and is set to FULL/EMPTY by an anchor. Once FULL (EMPTY), it moves
    to INTERMEDIATE once the *measured* heat moved through the circuits since the anchor
    -- excluding the modelled standby loss -- exceeds PCM_STATUS_DEADBAND out (in).
    """

    def __init__(
        self,
        links: PcmChargeLinks,
        host: ControllerHost[Any, Any],
        *,
        branch: PidController[PcmSensorValues, PcmControlValues, Any, Any],
        capacity: Joule = PCM_MODULE_CAPACITY,
    ) -> None:
        """The estimate of `host`'s module, whose flow balance branch is `branch`.

        It reads the heat meters of the circuits `links` declares, each with its
        purge volume, and their heating.
        """
        self._links = links
        self._host = host
        self.branch = branch
        self._time = host._time
        self._capacity = capacity
        self._heating_power = links.heating_power
        self._purge_volumes = tuple(links.purge_volumes)
        self._purged = [0.0] * len(self._purge_volumes)
        self._energy: Joule | None = None
        self._charging_state = PcmChargingState.IDLE
        self._previous: datetime | None = None
        self._full_since: datetime | None = None
        self._empty_since: datetime | None = None
        self._charge_status = PcmChargeStatus.UNKNOWN
        self._net_since_anchor: Joule = 0.0

    def step(self, sensor_values: PcmSensorValues) -> None:
        """Updates the estimate from this tick's heat meters and heating."""
        heating = self._links.heating
        self(
            *(heat(sensor_values) for heat in self._links.circuits),
            heating=heating is not None and heating(self._host._current_values).value,
        )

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

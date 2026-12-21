"""How a control declares its controllers and builds them.

A module subclasses `ControllerSet` once with its Sensor values, Control
values, Parameters and Control mode, declares each controller through that
subclass as an attribute of its control, and the control, which subclasses
it too, builds them all with `self._build_controllers()`.
"""

from collections.abc import Callable
from datetime import datetime
from inspect import signature
from typing import Any, ClassVar, Protocol, TypeIs

from thrs.control.controllers import (
    FlowBalanceController,
    FlowDistributionController,
    FlowPumpController,
    PcmChargeController,
    PidController,
    PumpSelector,
)
from thrs.control.declarations import (
    BranchLinks,
    Computed,
    Declaration,
    FlowBalanceLinks,
    FlowDistributionLinks,
    FlowPumpLinks,
    ModeTarget,
    OutputLimit,
    PcmChargeLinks,
    PidLinks,
    PumpsLinks,
    Share,
    Sum,
)
from thrs.control.modules.pcm.io import PcmControlValues, PcmSensorValues
from thrs.control.state import ControlMode
from thrs.input_output.base import ThrsValues
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.sensor import HeatTransferDevice
from thrs.input_output.definitions.units import Liter, Tuning, Watt
from thrs.input_output.links import Link, MeasurementLink, ParameterLink


class ControllerHost[ControlValues, Parameters, Mode: ControlMode = ControlMode](
    Protocol
):
    """The attributes of a control that the controllers it builds read.

    A controller that does not read the Control mode leaves `Mode` out.
    """

    @property
    def _current_values(self) -> ControlValues: ...

    @property
    def _parameters(self) -> Parameters: ...

    @property
    def _time(self) -> Callable[[], datetime]: ...

    @property
    def mode(self) -> Mode: ...


class _Building[ControlValues, Parameters, Mode: ControlMode](
    ControllerHost[ControlValues, Parameters, Mode], Protocol
):
    """A control building its controllers: a host that knows its declarations."""

    _declared: ClassVar[tuple[tuple[str, Declaration[Any]], ...]]


def _references(declaration: Declaration[Any]) -> list[Declaration[Any]]:
    """The declarations of the controllers `declaration` acts on or is built over."""
    match declaration:
        case PidLinks(actuator=BranchLinks() | PumpsLinks() as actuator):
            return [actuator]
        case FlowPumpLinks(actuator=actuator) | PcmChargeLinks(branch=actuator):
            return [actuator]
        case (
            FlowBalanceLinks(branches=branches, pump=None)
            | FlowDistributionLinks(branches=branches)
        ):
            return [*branches]
        case FlowBalanceLinks(branches=branches, pump=FlowPumpLinks() as pump):
            return [*branches, pump]
        case _:
            return []


def _picks_by_mode[Parameters, Mode](
    target: ParameterLink[Parameters, float] | Callable[[Parameters, Mode], float],
) -> TypeIs[Callable[[Parameters, Mode], float]]:
    return len(signature(target).parameters) > 1


def _limit[Parameters: ThrsValues, Mode: ControlMode](
    limit: ParameterLink[Parameters, float]
    | Callable[[Parameters, Mode], float]
    | float,
) -> OutputLimit[Parameters, Mode]:
    if callable(limit) and _picks_by_mode(limit):
        return ModeTarget(pick=limit)
    return limit


def _opening[Parameters](
    opening: ParameterLink[Parameters, float] | float,
    host: ControllerHost[Any, Parameters],
) -> Callable[[], float]:
    if callable(opening):
        return lambda: opening(host._parameters)
    return lambda: opening


class ControllerSet[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
    Mode: ControlMode = ControlMode,
]:
    """A control's controllers, each declared with the fields it links to.

    Subclass it once per module with its Sensor values, Control values,
    Parameters and, where a Target is picked by it, Control mode, and make
    that subclass the control's base. Declare each controller through the
    subclass, which types the Links for pyrefly, as an attribute of the
    control's class.

    The control builds each declaration into its running controller, in the
    order declared, and connects them as declared: a PID controller to the
    branch it feeds or the pumps it drives, a pump controller to its pumps, a
    flow balance to its branches and pump. On the built
    control each attribute is the running controller; on the class it is the
    declaration. A declaration may only refer to one declared before it in the
    same class, which is checked when the class is created.
    """

    @classmethod
    def pid(
        cls,
        *,
        measurement: MeasurementLink[SensorValues],
        actuator: Link[ControlValues, float]
        | PumpsLinks[ControlValues]
        | BranchLinks[SensorValues, ControlValues, Parameters],
        target: ParameterLink[Parameters, float]
        | Callable[[Parameters, Mode], float]
        | Computed,
        tuning: ParameterLink[Parameters, Tuning],
        output_limits: tuple[
            ParameterLink[Parameters, float]
            | Callable[[Parameters, Mode], float]
            | float,
            ParameterLink[Parameters, float]
            | Callable[[Parameters, Mode], float]
            | float,
        ] = (0, 1),
    ) -> PidLinks[SensorValues, ControlValues, Parameters, Mode]:
        """A PID controller.

        Its actuator is a field, pumps of which it drives the one running, or a
        flow balance branch whose Target it sets. Its target is a Parameter, or
        a function of the Parameters and the Control mode that picks one, such
        as `lambda parameters, mode: parameters.a if mode.is_warmup else
        parameters.b`. Each output limit is a number, a Parameter or such a
        function.
        """
        lowest, highest = output_limits
        return PidLinks(
            measurement=measurement,
            actuator=actuator,
            target=(
                ModeTarget(pick=target)
                if not isinstance(target, Computed) and _picks_by_mode(target)
                else target
            ),
            tuning=tuning,
            output_limits=(_limit(lowest), _limit(highest)),
        )

    @classmethod
    def flow_branch(
        cls,
        *,
        actuator: Link[ControlValues, float],
        measurement: Link[SensorValues, float] | list[Link[SensorValues, float]],
        target: list[ParameterLink[Parameters, float]],
        tuning: ParameterLink[Parameters, Tuning],
        output_limits: tuple[
            ParameterLink[Parameters, float]
            | Callable[[Parameters, Mode], float]
            | float,
            ParameterLink[Parameters, float]
            | Callable[[Parameters, Mode], float]
            | float,
        ] = (0, 1),
    ) -> BranchLinks[SensorValues, ControlValues, Parameters]:
        """A flow balance branch, measuring a flow or the sum of a list of flows.

        Its output limits are given as a PID controller's are.
        """
        lowest, highest = output_limits
        return BranchLinks(
            actuator=actuator,
            measurement=Sum(flows=measurement)
            if isinstance(measurement, list)
            else measurement,
            target=target,
            tuning=tuning,
            output_limits=(_limit(lowest), _limit(highest)),
        )

    @classmethod
    def distribution_branch(
        cls,
        *,
        actuator: Link[ControlValues, float],
        measurement: Link[SensorValues, float] | list[Link[SensorValues, float]],
        ratio: ParameterLink[Parameters, float] | None,
        tuning: ParameterLink[Parameters, Tuning],
    ) -> BranchLinks[SensorValues, ControlValues, Parameters]:
        """A flow distribution branch, measuring a flow or the sum of a list of flows.

        Without a ratio Parameter it takes the rest of the flow.
        """
        return BranchLinks(
            actuator=actuator,
            measurement=Sum(flows=measurement)
            if isinstance(measurement, list)
            else measurement,
            target=Share(ratio=ratio),
            tuning=tuning,
        )

    @classmethod
    def pumps(
        cls, *, dutypoints: list[Link[ControlValues, float]]
    ) -> PumpsLinks[ControlValues]:
        """Pumps that take turns, each linked by its dutypoint."""
        return PumpsLinks(dutypoints=dutypoints)

    @classmethod
    def flow_pump(
        cls,
        *,
        actuator: PumpsLinks[ControlValues],
        tuning: ParameterLink[Parameters, Tuning],
        output_limits: tuple[
            ParameterLink[Parameters, float]
            | Callable[[Parameters, Mode], float]
            | float,
            ParameterLink[Parameters, float]
            | Callable[[Parameters, Mode], float]
            | float,
        ],
    ) -> FlowPumpLinks[SensorValues, ControlValues, Parameters]:
        """A flow balance's pump controller, driving whichever `actuator` pump runs.

        Its output limits are given as a PID controller's are.
        """
        lowest, highest = output_limits
        return FlowPumpLinks(
            actuator=actuator,
            tuning=tuning,
            output_limits=(_limit(lowest), _limit(highest)),
        )

    @classmethod
    def pcm_charge(
        cls,
        *,
        circuits: list[tuple[Callable[[PcmSensorValues], HeatTransferDevice], Liter]],
        branch: BranchLinks[PcmSensorValues, PcmControlValues, Parameters],
        heating: Link[PcmControlValues, bool] | None = None,
        heating_power: Watt = 0.0,
    ) -> PcmChargeLinks:
        """A PCM module's charge estimate, over `circuits` of (heat meter, purge volume)."""
        return PcmChargeLinks(
            circuits=[heat for heat, _ in circuits],
            purge_volumes=[purge_volume for _, purge_volume in circuits],
            heating=heating,
            heating_power=heating_power,
            branch=branch,
        )

    @classmethod
    def flow_balance(
        cls,
        *,
        branches: list[BranchLinks[SensorValues, ControlValues, Parameters]],
        pump: FlowPumpLinks[SensorValues, ControlValues, Parameters] | None = None,
        inactive_opening: ParameterLink[Parameters, float] | float = Valve.CLOSED,
    ) -> FlowBalanceLinks[SensorValues, ControlValues, Parameters]:
        """A flow balance over `branches`, driving `pump` where it has one.

        An inactive branch's valve sits at `inactive_opening`.
        """
        return FlowBalanceLinks(
            branches=branches, pump=pump, inactive_opening=inactive_opening
        )

    @classmethod
    def flow_distribution(
        cls,
        *,
        branches: list[BranchLinks[SensorValues, ControlValues, Parameters]],
    ) -> FlowDistributionLinks[SensorValues, ControlValues, Parameters]:
        """A flow distribution over `branches`; exactly one has no ratio Parameter."""
        return FlowDistributionLinks(branches=branches)

    # The declarations among the class's own attributes, in the order declared.
    _declared: ClassVar[tuple[tuple[str, Declaration[Any]], ...]] = ()

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        declared = tuple(
            (name, value)
            for name, value in vars(cls).items()
            if isinstance(value, Declaration)
        )
        for index, (name, declaration) in enumerate(declared):
            earlier = [other for _, other in declared[:index]]
            if any(reference not in earlier for reference in _references(declaration)):
                raise TypeError(
                    f"{cls.__name__}.{name} refers to a controller not declared "
                    "before it in the same set"
                )
        cls._declared = declared

    def controller_values(
        self,
    ) -> dict[str, ThrsValues]:
        """What each built controller publishes, under its name.

        A flow balance or distribution publishes nothing of its own.
        """
        built = ((name, getattr(self, name)) for name, _ in self._declared)
        return {
            name: controller.values()
            for name, controller in built
            if isinstance(
                controller,
                (PidController, FlowPumpController, PcmChargeController),
            )
        }

    def _build_controllers(
        self: _Building[ControlValues, Parameters, Mode],
    ) -> None:
        """Builds every declared controller, for this control."""
        built: list[tuple[Declaration[Any], object]] = []

        def running[T](declaration: Declaration[Any], kind: type[T]) -> T:
            controller = next(
                controller for declared, controller in built if declared == declaration
            )
            if not isinstance(controller, kind):
                raise TypeError(f"Expected a {kind.__name__}, built {controller!r}")
            return controller

        for name, declaration in self._declared:
            controller: object
            if isinstance(declaration, PidLinks):
                actuator = declaration.actuator
                controller = PidController(
                    declaration,
                    self,
                    feeds=(
                        running(actuator, PidController)
                        if isinstance(actuator, BranchLinks)
                        else None
                    ),
                    pumps=(
                        running(actuator, PumpSelector)
                        if isinstance(actuator, PumpsLinks)
                        else None
                    ),
                )
            elif isinstance(declaration, BranchLinks):
                controller = PidController(declaration, self)
            elif isinstance(declaration, PumpsLinks):
                controller = PumpSelector(declaration, self)
            elif isinstance(declaration, FlowPumpLinks):
                controller = FlowPumpController(
                    declaration,
                    self,
                    pumps=running(declaration.actuator, PumpSelector),
                )
            elif isinstance(declaration, PcmChargeLinks):
                controller = PcmChargeController(
                    declaration,
                    self,
                    branch=running(declaration.branch, PidController),
                )
            elif isinstance(declaration, FlowBalanceLinks):
                pump = declaration.pump
                controller = FlowBalanceController(
                    [
                        (branch, running(branch, PidController))
                        for branch in declaration.branches
                    ],
                    self._time,
                    pump=None if pump is None else running(pump, FlowPumpController),
                    inactive_opening=_opening(declaration.inactive_opening, self),
                )
            elif isinstance(declaration, FlowDistributionLinks):
                controller = FlowDistributionController(
                    [
                        (branch, running(branch, PidController))
                        for branch in declaration.branches
                    ],
                    self,
                )
            else:
                raise TypeError(f"Cannot build {name}: {declaration!r}")
            built.append((declaration, controller))
            setattr(self, name, controller)

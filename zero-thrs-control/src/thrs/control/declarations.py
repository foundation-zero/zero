"""Controllers declared with the fields they link to.

A module declares each controller once, as an attribute of its control,
through its subclass of `ControllerSet`, which types the Links for pyrefly. A
declaration holds the controller's Links: it publishes them in its Controller
state field, and the control builds the running controller from it when it
builds its controllers, with `self._build_controllers()`.

Each field publishes as what it holds: a Link as the path of the field it
reads, a list of Links as the candidates the control picks from, output limits
as the path of each one that follows a Parameter and the number of each fixed
one, a `Sum` as `{"sum": [...]}` paths that are added up, a branch as
`{"controller": path}` the controller acting on that path, pumps as the list of
their dutypoints, a `Share` as `{"ratio": path}` or the rest of the flow, and a
`Computed` as `{"computed": ...}` a value the control works out.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from typing import TYPE_CHECKING, Any, ClassVar, Self, overload

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator
from pydantic.fields import FieldInfo

from thrs.control.modules.pcm.io import PcmControlValues, PcmSensorValues
from thrs.control.state import ControlMode
from thrs.input_output.base import ThrsValues
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.sensor import HeatTransferDevice
from thrs.input_output.definitions.units import Liter, Tuning, Watt
from thrs.input_output.links import (
    Link,
    MeasurementLink,
    ParameterLink,
    link_candidates,
    link_path,
)

if TYPE_CHECKING:
    from thrs.control.controller_set import ControllerSet

    # The running controllers named in the declarations' base classes, in strings
    # that ruff does not read.
    from thrs.control.controllers import (  # noqa: F401
        FlowBalanceController,
        FlowDistributionController,
        FlowPumpController,
        PcmChargeController,
        PidController,
        PumpSelector,
    )


class Computed(BaseModel):
    """A value the control works out every tick, as `description` says."""

    model_config = ConfigDict(frozen=True)

    description: str


class ModeTarget[Parameters: ThrsValues, Mode: ControlMode](BaseModel):
    """A target that `pick` takes from the Parameters by the Control mode."""

    model_config = ConfigDict(frozen=True)

    pick: Callable[[Parameters, Mode], float]


type OutputLimit[Parameters: ThrsValues, Mode: ControlMode] = (
    ParameterLink[Parameters, float] | ModeTarget[Parameters, Mode] | float
)


def _link_or_number(item: object) -> JsonValue:
    """A Link as its path, a fixed number, such as an output limit, as itself.

    A limit picked by the Control mode publishes as the paths it picks from.
    """
    if isinstance(item, ModeTarget):
        candidates: list[JsonValue] = [*link_candidates(item.pick)]
        return candidates
    if callable(item):
        return link_path(item)
    if isinstance(item, int | float):
        return item
    raise TypeError(f"Cannot publish {item!r}: neither a Link nor a number")


class Declaration[Running](BaseModel):
    """What a control builds one of its controllers from, a `Running` controller.

    On a built control the attribute holding a declaration holds its running
    controller instead; this types it so for pyrefly.
    """

    model_config = ConfigDict(frozen=True)

    @overload
    def __get__(
        self, instance: ControllerSet[Any, Any, Any, Any], owner: type
    ) -> Running: ...
    @overload
    def __get__(self, instance: object, owner: type) -> Self: ...
    def __get__(self, instance: object, owner: type) -> Self | Running:
        """The running controller on a built set, this declaration elsewhere.

        Elsewhere is on the control's class and in another declaration's field.
        """
        return self

    # The component type of its Controller state field, on the kinds that have one.
    _component_type: ClassVar[str]

    @property
    def links(self) -> dict[str, JsonValue]:
        """Each field holding Links, published as what it holds, under its name."""
        links: dict[str, JsonValue] = {}
        for name, value in self:
            match value:
                case Computed(description=description):
                    links[name] = {"computed": description}
                case ModeTarget(pick=pick):
                    candidates: list[JsonValue] = [*link_candidates(pick)]
                    links[name] = candidates
                case Share(ratio=ratio):
                    links[name] = (
                        {"computed": "the rest of the total flow"}
                        if ratio is None
                        else {"ratio": link_path(ratio)}
                    )
                case Sum(flows=flows):
                    summed: list[JsonValue] = [link_path(flow) for flow in flows]
                    links[name] = {"sum": summed}
                case BranchLinks(actuator=actuator):
                    links[name] = {"controller": link_path(actuator)}
                case PumpsLinks(dutypoints=dutypoints):
                    pumps: list[JsonValue] = [link_path(pump) for pump in dutypoints]
                    links[name] = pumps
                case list() | tuple() if any(
                    callable(item) or isinstance(item, ModeTarget) for item in value
                ):
                    items: list[object] = [*value]
                    links[name] = [_link_or_number(item) for item in items]
                case _ if callable(value):
                    links[name] = link_path(value)
                case _:
                    pass
        return links

    @property
    def values_field(self) -> FieldInfo:
        """The Controller state field's metadata: its component type and Links.

        Only a kind with a Controller state field of its own has a component type.
        """
        return Field(
            json_schema_extra={
                "component_type": self._component_type,
                "links": self.links,
            }
        )


class PidLinks[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
    Mode: ControlMode = ControlMode,
](Declaration["PidController[SensorValues, ControlValues, Parameters, Mode]"]):
    """A PID controller that measures, drives, works towards and is tuned by fields.

    Its actuator is a field, pumps of which it drives the one running, or the
    flow balance branch whose Target it sets; that branch must neither follow
    a single target Parameter nor take a share of a distribution, either of
    which would overwrite that Target on every tick. Its Target follows a
    Parameter, is picked from the Parameters by the Control mode, or is
    computed by the control. Each output limit is fixed, follows a Parameter
    or is picked from the Parameters by the Control mode.
    """

    _component_type: ClassVar[str] = "pid_controller"

    measurement: MeasurementLink[SensorValues]
    actuator: (
        Link[ControlValues, float]
        | PumpsLinks[ControlValues]
        | BranchLinks[SensorValues, ControlValues, Parameters]
    )
    target: Computed | ModeTarget[Parameters, Mode] | ParameterLink[Parameters, float]
    tuning: ParameterLink[Parameters, Tuning]
    output_limits: tuple[OutputLimit[Parameters, Mode], OutputLimit[Parameters, Mode]]

    @model_validator(mode="after")
    def _check_branch_takes_its_target(self) -> Self:
        if isinstance(self.actuator, BranchLinks) and (
            isinstance(self.actuator.target, Share) or len(self.actuator.target) == 1
        ):
            raise ValueError(
                "A controller cannot feed a branch that follows a target Parameter "
                "or takes a share of a distribution"
            )
        return self


class Share[Parameters: ThrsValues](BaseModel):
    """A distribution branch's Target: its ratio Parameter of the total flow.

    Without a ratio Parameter, the branch takes the rest.
    """

    model_config = ConfigDict(frozen=True)

    ratio: ParameterLink[Parameters, float] | None


class Sum[Values: ThrsValues](BaseModel):
    """Flows that are added up, such as those of a branch with several meters."""

    model_config = ConfigDict(frozen=True)

    flows: list[Link[Values, float]]


class BranchLinks[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
](Declaration["PidController[SensorValues, ControlValues, Parameters, ControlMode]"]):
    """One valve of a flow balance or distribution, with the PID controller on it.

    It measures a flow or the sum of several. In a flow balance it follows its one
    target Parameter, or with several the control sets its Target; in a
    distribution it works towards its share of the total flow. Its output
    limits are given as a PID controller's are.
    """

    _component_type: ClassVar[str] = "pid_controller"

    actuator: Link[ControlValues, float]
    measurement: Link[SensorValues, float] | Sum[SensorValues]
    tuning: ParameterLink[Parameters, Tuning]
    target: list[ParameterLink[Parameters, float]] | Share[Parameters]
    output_limits: tuple[OutputLimit[Parameters, Any], OutputLimit[Parameters, Any]] = (
        0,
        1,
    )


class PumpsLinks[ControlValues: ThrsValues](Declaration["PumpSelector[ControlValues]"]):
    """Pumps that take turns, one running at a time, each linked by its dutypoint."""

    model_config = ConfigDict(frozen=True)

    dutypoints: list[Link[ControlValues, float]]


class FlowPumpLinks[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
](Declaration["FlowPumpController[SensorValues, ControlValues, Parameters]"]):
    """The PID controller on a flow balance's pumps.

    It works towards the sum of the active branches' Targets on the sum of their
    flows, driving whichever of its pumps is running.
    """

    _component_type: ClassVar[str] = "pid_controller"

    actuator: PumpsLinks[ControlValues]
    tuning: ParameterLink[Parameters, Tuning]
    output_limits: tuple[OutputLimit[Parameters, Any], OutputLimit[Parameters, Any]]
    measurement: Computed = Computed(description="the sum of its branches' flows")
    target: Computed = Computed(description="the sum of its branches' Targets")


class PcmChargeLinks(Declaration["PcmChargeController"]):
    """The charge estimate of one PCM module, over the heat meters of its circuits.

    Each circuit is a heat meter, with in `purge_volumes` the volume that must
    pass it before its readings count. A module with a heating element adds
    its power while the Link `heating` reads on. `branch` is the module's flow
    balance branch.
    """

    _component_type: ClassVar[str] = "pcm_charge_controller"

    circuits: list[Callable[[PcmSensorValues], HeatTransferDevice]]
    purge_volumes: list[Liter]
    heating: Link[PcmControlValues, bool] | None
    heating_power: Watt
    branch: BranchLinks[PcmSensorValues, PcmControlValues, Any]


class FlowBalanceLinks[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
](Declaration["FlowBalanceController[SensorValues, ControlValues, Parameters]"]):
    """A flow balance over its branches, driving its pump where it has one.

    An inactive branch's valve sits at `inactive_opening`.
    """

    model_config = ConfigDict(frozen=True)

    branches: list[BranchLinks[SensorValues, ControlValues, Parameters]]
    pump: FlowPumpLinks[SensorValues, ControlValues, Parameters] | None
    inactive_opening: ParameterLink[Parameters, float] | float = Valve.CLOSED

    @model_validator(mode="after")
    def _check_no_branch_takes_a_share(self) -> Self:
        if any(isinstance(branch.target, Share) for branch in self.branches):
            raise ValueError("A flow balance branch cannot take a share of the flow")
        return self


class FlowDistributionLinks[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
](Declaration["FlowDistributionController[SensorValues, ControlValues, Parameters]"]):
    """A flow distribution over its branches, one of which takes the rest."""

    model_config = ConfigDict(frozen=True)

    branches: list[BranchLinks[SensorValues, ControlValues, Parameters]]

    @model_validator(mode="after")
    def _check_each_takes_a_share_and_one_the_rest(self) -> Self:
        shares = [branch.target for branch in self.branches]
        if not all(isinstance(share, Share) for share in shares):
            raise ValueError("Each distribution branch must take a share of the flow")
        if (
            sum(isinstance(share, Share) and share.ratio is None for share in shares)
            != 1
        ):
            raise ValueError("Exactly one branch must take the rest of the flow")
        return self


type _Read[Values] = Callable[[Values], object]
"""Reads one field of `Values`, such as a sensor, or a computed property."""

type _Pairs[Group, Module] = list[
    tuple[_Read[Group], _Read[Module] | list[_Read[Module]]]
]


@dataclass(frozen=True)
class SubControlLinks[
    GroupSensorValues: ThrsValues,
    GroupControlValues: ThrsValues,
    GroupParameters: ThrsValues,
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
]:
    """Where a module's sub-control reads its values from, as far as its controllers do.

    The sub-control is a control of its own, with its own models and controllers,
    and the module builds its models however it likes. This pairs each field its
    controllers read with the module's field, or list of fields, it comes from:
    measurements in `sensor_values`, actuators in `control_values`, the rest in
    `parameters`. A computed property of the sub-control's Sensor values is paired
    in `summed` or `picked` with the list field it adds up or picks one of.
    `published` gives a controller's Controller state field on the module, with
    its Links in the module's fields.
    """

    sensor_values: _Pairs[GroupSensorValues, SensorValues]
    control_values: _Pairs[GroupControlValues, ControlValues]
    parameters: _Pairs[GroupParameters, Parameters]
    summed: list[tuple[_Read[GroupSensorValues], _Read[GroupSensorValues]]] = field(
        default_factory=list
    )
    picked: list[tuple[_Read[GroupSensorValues], _Read[GroupSensorValues]]] = field(
        default_factory=list
    )

    def published(
        self,
        controller: PidLinks[GroupSensorValues, GroupControlValues, GroupParameters],
    ) -> FieldInfo:
        """The module's Controller state field for one of the sub-control's controllers."""
        links = {
            role: _translated(value, partial(self._module_path, role))
            for role, value in controller.links.items()
        }
        return Field(
            json_schema_extra={"component_type": "pid_controller", "links": links}
        )

    def _module_path(self, role: str, path: str) -> JsonValue:
        """The module's path, or paths, for `path` into the sub-control's model."""
        head, _, rest = path.partition(".")
        match role:
            case "measurement":
                for computed, source in self.summed:
                    if link_path(computed) == head:
                        paths = _paired(self.sensor_values, link_path(source), rest)
                        return {"sum": paths}
                for computed, source in self.picked:
                    if link_path(computed) == head:
                        return _paired(self.sensor_values, link_path(source), rest)
                return _paired(self.sensor_values, head, rest)
            case "actuator":
                return _paired(self.control_values, head, rest)
            case _:
                return _paired(self.parameters, head, rest)


def _paired[Group, Module](
    pairs: _Pairs[Group, Module], head: str, rest: str
) -> JsonValue:
    """The module's paths paired with the sub-control's field `head`, then `rest`."""
    suffix = f".{rest}" if rest else ""
    for group, module in pairs:
        if link_path(group) == head:
            if isinstance(module, list):
                return [f"{link_path(read)}{suffix}" for read in module]
            return f"{link_path(module)}{suffix}"
    raise ValueError(f"The sub-control's {head} is paired with no field of the module")


def _translated(value: JsonValue, translate: Callable[[str], JsonValue]) -> JsonValue:
    """A controller's published Links with each path translated by `translate`."""
    match value:
        case str():
            return translate(value)
        case list():
            return [_translated(item, translate) for item in value]
        case {"computed": _}:
            return value
        case dict():
            return {key: _translated(item, translate) for key, item in value.items()}
        case _:
            return value

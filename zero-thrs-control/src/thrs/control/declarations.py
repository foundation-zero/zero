"""Controllers declared with the fields they link to.

A module declares each controller once, through its subclass of
`ControllerSet`, which types the Links for pyrefly. A declaration holds the
controller's Links: it publishes them in its Controller state field, and the
control builds the running controller from it, such as
`LinkedPidController(HEAT_DUMP, self)`.
"""

from collections.abc import Callable

from pydantic import BaseModel, ConfigDict, Field, JsonValue
from pydantic.fields import FieldInfo

from thrs.control.state import ControlMode
from thrs.input_output.base import ThrsValues
from thrs.input_output.definitions.units import Tuning
from thrs.input_output.links import Link, ParameterLink, link_candidates, link_path


class ModeTarget[Parameters: ThrsValues, Mode: ControlMode](BaseModel):
    """A target that `pick` takes from the Parameters by the Control mode."""

    model_config = ConfigDict(frozen=True)

    pick: Callable[[Parameters, Mode], float]


def _link_or_number(item: object) -> JsonValue:
    """A Link as its path, a fixed number, such as an output limit, as itself."""
    if callable(item):
        return link_path(item)
    if isinstance(item, int | float):
        return item
    raise TypeError(f"Cannot publish {item!r}: neither a Link nor a number")


class Declaration(BaseModel):
    """A controller's Links, which its Controller state field publishes."""

    model_config = ConfigDict(frozen=True)

    @property
    def links(self) -> dict[str, JsonValue]:
        """Each field holding Links, published as what it holds, under its name."""
        links: dict[str, JsonValue] = {}
        for name, value in self:
            match value:
                case ModeTarget(pick=pick):
                    candidates: list[JsonValue] = [*link_candidates(pick)]
                    links[name] = candidates
                case list() | tuple() if any(callable(item) for item in value):
                    items: list[object] = [*value]
                    links[name] = [_link_or_number(item) for item in items]
                case _ if callable(value):
                    links[name] = link_path(value)
                case _:
                    pass
        return links

    @property
    def values_field(self) -> FieldInfo:
        """The Controller state field's metadata: its component type and Links."""
        return Field(
            json_schema_extra={"component_type": "pid_controller", "links": self.links}
        )


class PidLinks[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
    Mode: ControlMode = ControlMode,
](Declaration):
    """A PID controller that measures, drives, works towards and is tuned by fields.

    Its Target follows a Parameter or is picked from the Parameters by the
    Control mode; declared without a target, the control sets it. Each
    output limit is fixed or follows a Parameter.
    """

    measurement: Link[SensorValues, float]
    actuator: Link[ControlValues, float]
    target: ModeTarget[Parameters, Mode] | ParameterLink[Parameters, float] | None
    tuning: ParameterLink[Parameters, Tuning]
    output_limits: tuple[
        ParameterLink[Parameters, float] | float,
        ParameterLink[Parameters, float] | float,
    ]

"""How a module declares its controllers.

A module subclasses `ControllerSet` once with its Sensor values, Control
values, Parameters and Control mode and declares each controller through that
subclass. Its control builds the running controller from a declaration, such
as `LinkedPidController(HEAT_DUMP, self)`.
"""

from collections.abc import Callable
from datetime import datetime
from inspect import signature
from typing import Protocol, TypeIs

from thrs.control.declarations import ModeTarget, PidLinks
from thrs.control.state import ControlMode
from thrs.input_output.base import ThrsValues
from thrs.input_output.definitions.units import Tuning
from thrs.input_output.links import Link, ParameterLink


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


def _picks_by_mode[Parameters, Mode](
    target: ParameterLink[Parameters, float] | Callable[[Parameters, Mode], float],
) -> TypeIs[Callable[[Parameters, Mode], float]]:
    return len(signature(target).parameters) > 1


class ControllerSet[
    SensorValues: ThrsValues,
    ControlValues: ThrsValues,
    Parameters: ThrsValues,
    Mode: ControlMode = ControlMode,
]:
    """A control's controllers, each declared with the fields it links to.

    Subclass it once per module with its Sensor values, Control values,
    Parameters and, where a Target is picked by it, Control mode, and declare
    each controller through the subclass, which types the Links for pyrefly.
    """

    @classmethod
    def pid(
        cls,
        *,
        measurement: Link[SensorValues, float],
        actuator: Link[ControlValues, float],
        target: ParameterLink[Parameters, float]
        | Callable[[Parameters, Mode], float]
        | None,
        tuning: ParameterLink[Parameters, Tuning],
        output_limits: tuple[
            ParameterLink[Parameters, float] | float,
            ParameterLink[Parameters, float] | float,
        ] = (0, 1),
    ) -> PidLinks[SensorValues, ControlValues, Parameters, Mode]:
        """A PID controller.

        Its target is a Parameter, a function of the Parameters and the
        Control mode that picks one, such as `lambda parameters, mode:
        parameters.a if mode.is_warmup else parameters.b`, or None where the
        control sets it.
        """
        return PidLinks(
            measurement=measurement,
            actuator=actuator,
            target=(
                ModeTarget(pick=target)
                if target is not None and _picks_by_mode(target)
                else target
            ),
            tuning=tuning,
            output_limits=output_limits,
        )

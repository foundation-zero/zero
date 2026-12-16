from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Literal, Protocol, Self, cast, override

from thrs.input_output.base import ThrsValues, initial_field

type ControlModes = Literal["manual", "automatic"]


class AutomationMode(ThrsValues):
    mode: ControlModes


class ControlMode(ThrsValues):
    @override
    def __str__(self) -> str:
        values = [
            getattr(self, field_name)
            if isinstance(getattr(self, field_name), str)
            else f"{field_name}: {getattr(self, field_name)!s}"
            for field_name, field_info in type(self).model_fields.items()
        ]

        return ", ".join(values)


class _Publishing(Protocol):
    """A control with built controllers, such as a ControllerSet."""

    def controller_values(self) -> Mapping[str, ThrsValues]: ...


class ControlState[C: ThrsValues, P: ThrsValues, M: ThrsValues](ThrsValues):
    """What a module's controller publishes about itself, besides its own controllers.

    A module's controller state subclasses this and adds its controllers as components.
    """

    automation_mode: AutomationMode = AutomationMode(mode="manual")
    # The manual controls, which Switching fills; `None` only without it.
    manual_values: C | None = None
    # The automatic control's mode, `None` while manual.
    control_mode: M | None = None
    parameters: P

    @classmethod
    def from_controllers(
        cls,
        control: _Publishing,
        /,
        *,
        parameters: P,
        control_mode: M,
        **fields: ThrsValues,
    ) -> Self:
        """The values of each of `control`'s controllers in its field of the same name.

        `fields` fills the fields of the components that are not its
        controllers, such as a helper control's controllers. pydantic, not
        pyrefly, checks those and the controllers' values.
        """
        return cls.model_validate(
            {
                **control.controller_values(),
                **fields,
                "parameters": parameters,
                "control_mode": control_mode,
            }
        )

    @override
    @classmethod
    def initial(cls, timestamp: datetime | None = None) -> Self:
        """The module's controllers at their initial values.

        Stamped at `timestamp` or now, with the default parameters and the
        defaults above.
        """
        stamped_at = timestamp or datetime.now(UTC)
        parameters_cls = cast(
            type[ThrsValues], cls.model_fields["parameters"].annotation
        )
        return cls(
            **{
                name: initial_field(field, stamped_at)
                for name, field in cls.model_fields.items()
                if name not in ControlState.model_fields
            },
            parameters=parameters_cls(),
        )

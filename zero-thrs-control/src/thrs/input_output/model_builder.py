import logging
from abc import ABC, abstractmethod
from collections.abc import Callable
from contextlib import suppress
from typing import Any

import structlog
from pydantic import TypeAdapter, ValidationError

from thrs.input_output.base import ThrsValues
from thrs.input_output.definitions.wire_context import WireContext

logger = structlog.stdlib.get_logger(__name__)


class ModelBuilder[T](ABC):
    """ModelBuilders is used to build instances of a class.

    It accepts a class and one or more input calls. If those `input` calls give enough information
    to create a instance of that class, `result` will return an instance.

    Given more `input` calls the class will keep `result` updated.
    """

    @abstractmethod
    def input(self, field: str, json: str | bytes) -> None: ...

    @abstractmethod
    def result(self) -> T | None: ...


class PartialModelBuilder[T: ThrsValues](ModelBuilder[T]):
    """ModelBuilder that handles partial input.

    Each input call is expected to set one field in the model. Given an `initial`
    model, the builder starts from it, and each input call overrides one of its
    fields.
    """

    def __init__(
        self,
        cls: type[T],
        validation_context: WireContext | None = None,
        initial: T | None = None,
    ) -> None:
        self._cls = cls
        self._validation_context = validation_context
        self._value: T | None = initial
        self._values: dict[str, Any] = {} if initial is None else dict(initial)
        self._fields: dict[str, TypeAdapter[Any]] = {
            field_name: TypeAdapter(field.annotation)
            for field_name, field in cls.model_fields.items()
            if field.annotation is not None
        }
        self._on_complete: list[Callable[[T], object]] = []

    def input(self, field: str, json: str | bytes) -> None:
        value = self._fields[field].validate_json(
            json, context=self._validation_context
        )

        self._values[field] = value

        was_complete = self._value is not None
        # Just try to create the object, we can't compare key sets because of optional values
        with suppress(ValidationError):
            self._value = self._cls(**self._values)

        if not was_complete and self._value is not None:
            for hook in self._on_complete:
                hook(self._value.model_copy(deep=True))

    def on_complete(self, hook: Callable[[T], object]) -> None:
        """Call `hook` once with a copy of the model when it is first complete.

        If it already is, `hook` is called now with a copy of the current one; a
        copy, so the hook can't change the result.
        """
        if self._value is not None:
            hook(self._value.model_copy(deep=True))
        else:
            self._on_complete.append(hook)

    def result(self) -> T | None:
        # The stdlib logger's level: until setup_logging() configures structlog, as in
        # tests, structlog's own `is_enabled_for` is true for every level.
        if logging.getLogger(__name__).isEnabledFor(logging.DEBUG):
            try:
                self._cls(**self._values)
            except ValidationError as e:
                logger.debug(
                    "Failed creating model",
                    exc_info=e,
                )

        return self._value

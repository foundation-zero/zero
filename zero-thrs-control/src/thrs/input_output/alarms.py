from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from functools import wraps
from inspect import getmembers


class Severity(Enum):
    WARNING = "warning"
    ALARM = "alarm"
    RESOLVED = "resolved"  # Severity written when a previously active alarm is no longer raised.


@dataclass
class Alarm:
    code: str
    message: str
    severity: Severity


class BaseAlarms[SensorValues, ControlValues, ControllerState]:
    def __init__(self, time_fn: Callable[[], datetime]) -> None:
        """Takes the module's clock, the one its control runs on."""
        self._time = time_fn
        self._checks = getmembers(
            self, lambda f: hasattr(f, "__alarm_code__") and f.__alarm_code__
        )
        codes = [f.__alarm_code__ for _, f in self._checks]
        duplicates = [item for item, count in Counter(codes).items() if count > 1]
        if duplicates:
            raise ValueError(
                f"Duplicate alarm codes found: {duplicates}. Each alarm code must be unique."
            )

    def check(
        self,
        sensor_values: SensorValues,
        control_values: ControlValues,
        controller_state: ControllerState,
    ) -> list[Alarm]:
        def _check() -> Iterator[Alarm]:
            for _, f in self._checks:
                alarm = f(sensor_values, control_values, controller_state)
                if alarm is not None:
                    yield alarm

        return list(_check())


def alarm[**P](
    code: str, severity: Severity
) -> Callable[[Callable[P, str | None]], Callable[P, Alarm | None]]:
    def _check(f: Callable[P, str | None]) -> Callable[P, Alarm | None]:
        @wraps(f)
        def _do(*args: P.args, **kwargs: P.kwargs) -> Alarm | None:
            message = f(*args, **kwargs)
            return Alarm(code, message, severity) if message is not None else None

        _do.__alarm_code__ = code  # pyrefly: ignore[missing-attribute]
        return _do

    return _check

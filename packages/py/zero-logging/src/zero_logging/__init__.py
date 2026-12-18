"""One log setup for every Python service: every record in the process goes to stdout."""

import logging
import os
import sys
import threading
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import structlog

if TYPE_CHECKING:
    from types import TracebackType

    from structlog.typing import EventDict, Processor, WrappedLogger

_FORMATS = ("json", "text")


def setup_logging() -> None:
    """Send the records of every logger, structlog's and the stdlib's, to stdout.

    ``LOG_LEVEL`` sets the root level (default ``INFO``). ``LOG_FORMAT`` is ``json`` or
    ``text``; unset, it is ``text`` on a terminal and ``json`` otherwise. Both take any
    case, and empty counts as unset. Calling it again replaces the earlier setup.

    An uncaught exception, in the main thread or another, is logged as well.
    """
    level = _level(os.environ.get("LOG_LEVEL") or "INFO")
    log_format = _log_format(os.environ.get("LOG_FORMAT") or None)
    shared: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        _add_timestamp,
    ]
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            *shared,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.StackInfoRenderer(),
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            # Extras first, so the shared fields win over an `extra={"level": ...}`.
            foreign_pre_chain=[
                structlog.stdlib.ExtraAdder(),
                _drop_message_copies,
                _rename_stack_info,
                *shared,
            ],
            processors=[
                structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                *_renderers(log_format),
            ],
        )
    )
    root = logging.getLogger()
    # Drops basicConfig's handler, also the one a module-level `logging.info()` adds,
    # and an earlier call's; pytest's handlers are subclasses and stay.
    for earlier in [h for h in root.handlers if type(h) is logging.StreamHandler]:
        root.removeHandler(earlier)
    root.addHandler(handler)
    root.setLevel(level)
    sys.excepthook = _log_uncaught
    threading.excepthook = _log_uncaught_in_thread


def _level(name: str) -> int:
    levels = logging.getLevelNamesMapping()
    if name.upper() not in levels:
        raise ValueError(f"LOG_LEVEL is {name!r}, not one of {', '.join(levels)}")
    return levels[name.upper()]


def _log_format(name: str | None) -> str:
    if name is None:
        return "text" if sys.stdout.isatty() else "json"
    if name.lower() not in _FORMATS:
        raise ValueError(f"LOG_FORMAT is {name!r}, not one of {', '.join(_FORMATS)}")
    return name.lower()


def _renderers(log_format: str) -> list[Processor]:
    if log_format == "text":
        return [
            structlog.dev.ConsoleRenderer(
                colors=False, exception_formatter=structlog.dev.plain_traceback
            )
        ]
    return [
        structlog.processors.format_exc_info,
        structlog.processors.EventRenamer("message"),
        structlog.processors.JSONRenderer(),
    ]


def _add_timestamp(
    _logger: WrappedLogger, _method_name: str, event_dict: EventDict
) -> EventDict:
    now = datetime.now(UTC).isoformat(timespec="milliseconds")
    event_dict["timestamp"] = now.replace("+00:00", "Z")
    return event_dict


def _drop_message_copies(
    _logger: WrappedLogger, _method_name: str, event_dict: EventDict
) -> EventDict:
    """Drop the copies of the message that ``ExtraAdder`` would add as fields.

    uvicorn adds one with terminal colours in ``extra``; a handler that formats the
    record before ours (pytest's caplog) leaves ``message`` and ``asctime`` on it.
    """
    for key in ("color_message", "message", "asctime"):
        event_dict.pop(key, None)
    return event_dict


def _rename_stack_info(
    _logger: WrappedLogger, _method_name: str, event_dict: EventDict
) -> EventDict:
    """Name a stdlib record's stack ``stack``, as structlog's StackInfoRenderer does."""
    if stack := event_dict.pop("stack_info", None):
        event_dict["stack"] = stack
    return event_dict


def _log_uncaught(
    exc_type: type[BaseException],
    exc_value: BaseException,
    exc_traceback: TracebackType | None,
) -> None:
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    # The root logger: dictConfig and fileConfig disable the loggers that exist, not it.
    logging.getLogger().critical(
        "Uncaught exception", exc_info=(exc_type, exc_value, exc_traceback)
    )


def _log_uncaught_in_thread(args: threading.ExceptHookArgs) -> None:
    if issubclass(args.exc_type, SystemExit):
        return
    logging.getLogger().critical(
        "Uncaught exception",
        exc_info=args.exc_value,
        extra={"thread_name": args.thread.name if args.thread else None},
    )

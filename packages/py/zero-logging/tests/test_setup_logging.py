import json
import logging
import logging.config
import re
import sys
import threading
from typing import TYPE_CHECKING, Any

import pytest
import structlog

from zero_logging import setup_logging

if TYPE_CHECKING:
    from collections.abc import Generator


@pytest.fixture(autouse=True)
def _restore_logging(monkeypatch: pytest.MonkeyPatch) -> Generator[None]:
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    monkeypatch.delenv("LOG_FORMAT", raising=False)
    monkeypatch.setattr(sys, "excepthook", sys.excepthook)
    monkeypatch.setattr(threading, "excepthook", threading.excepthook)
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    yield
    for logger in root.manager.loggerDict.values():
        if isinstance(logger, logging.Logger):
            logger.disabled = False
    root.handlers = handlers
    root.setLevel(level)
    structlog.reset_defaults()
    structlog.contextvars.clear_contextvars()


def _json_lines(capsys: pytest.CaptureFixture[str]) -> list[dict[str, Any]]:
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def test_stdlib_record_is_one_json_line(capsys: pytest.CaptureFixture[str]):
    setup_logging()

    logging.getLogger("thrs.module").info("Switched %s to %s", "pvt", "automatic")

    [line] = _json_lines(capsys)
    assert line == {
        "timestamp": line["timestamp"],
        "level": "info",
        "logger": "thrs.module",
        "message": "Switched pvt to automatic",
    }
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", line["timestamp"])


def test_structlog_event_keeps_its_fields(capsys: pytest.CaptureFixture[str]):
    setup_logging()

    structlog.get_logger("thrs.module").warning(
        "switched", group="pvt", mode="automatic"
    )

    [line] = _json_lines(capsys)
    assert line == {
        "timestamp": line["timestamp"],
        "level": "warning",
        "logger": "thrs.module",
        "message": "switched",
        "group": "pvt",
        "mode": "automatic",
    }


def test_exception_is_a_traceback_string(capsys: pytest.CaptureFixture[str]):
    setup_logging()

    try:
        int("pvt")
    except ValueError:
        logging.getLogger("zero_data").exception("Write failed")

    [line] = _json_lines(capsys)
    assert line["level"] == "error"
    assert line["message"] == "Write failed"
    assert line["exception"].startswith("Traceback (most recent call last):")
    assert line["exception"].endswith(
        "ValueError: invalid literal for int() with base 10: 'pvt'"
    )


def test_extra_fields_are_added_without_uvicorns_coloured_copy(
    capsys: pytest.CaptureFixture[str],
):
    setup_logging()

    logging.getLogger("uvicorn.error").info(
        "Started", extra={"broker": "atpx", "color_message": "\x1b[32mStarted\x1b[0m"}
    )

    [line] = _json_lines(capsys)
    assert line["broker"] == "atpx"
    assert "color_message" not in line


def test_extra_does_not_replace_the_shared_fields(
    capsys: pytest.CaptureFixture[str],
):
    setup_logging()

    logging.getLogger("thrs.module").warning(
        "Hot", extra={"level": 3, "logger": "x", "timestamp": 0}
    )

    [line] = _json_lines(capsys)
    assert (line["level"], line["logger"]) == ("warning", "thrs.module")
    assert line["timestamp"] != 0


def test_stdlib_stack_info_is_named_stack(capsys: pytest.CaptureFixture[str]):
    setup_logging()

    logging.getLogger("thrs.module").info("Switched", stack_info=True)

    [line] = _json_lines(capsys)
    assert "stack_info" not in line
    assert "test_stdlib_stack_info_is_named_stack" in line["stack"]


def test_structlog_stack_info_is_the_callers_stack(
    capsys: pytest.CaptureFixture[str],
):
    setup_logging()

    structlog.get_logger("thrs.module").info("switched", stack_info=True)

    [line] = _json_lines(capsys)
    assert "stack_info" not in line
    assert "test_structlog_stack_info_is_the_callers_stack" in line["stack"]


def test_uncaught_exception_is_logged(capsys: pytest.CaptureFixture[str]):
    setup_logging()

    try:
        int("pvt")
    except ValueError as error:
        sys.excepthook(type(error), error, error.__traceback__)

    [line] = _json_lines(capsys)
    assert line["level"] == "critical"
    assert line["logger"] == "root"
    assert line["message"] == "Uncaught exception"
    assert line["exception"].endswith(
        "ValueError: invalid literal for int() with base 10: 'pvt'"
    )


def test_uncaught_exception_is_logged_after_dict_config(
    capsys: pytest.CaptureFixture[str],
):
    setup_logging()
    logging.config.dictConfig({"version": 1})

    sys.excepthook(RuntimeError, RuntimeError("stopped"), None)

    [line] = _json_lines(capsys)
    assert line["message"] == "Uncaught exception"


def test_uncaught_exception_in_a_thread_is_logged(
    capsys: pytest.CaptureFixture[str],
):
    setup_logging()

    def fail() -> None:
        int("pvt")

    thread = threading.Thread(target=fail, name="poller")
    thread.start()
    thread.join()

    [line] = _json_lines(capsys)
    assert line["level"] == "critical"
    assert line["message"] == "Uncaught exception"
    assert line["thread_name"] == "poller"
    assert line["exception"].endswith(
        "ValueError: invalid literal for int() with base 10: 'pvt'"
    )


def test_system_exit_in_a_thread_is_not_logged(capsys: pytest.CaptureFixture[str]):
    setup_logging()

    def stop() -> None:
        raise SystemExit

    thread = threading.Thread(target=stop)
    thread.start()
    thread.join()

    assert capsys.readouterr() == ("", "")


def test_keyboard_interrupt_is_left_to_python(capsys: pytest.CaptureFixture[str]):
    setup_logging()

    sys.excepthook(KeyboardInterrupt, KeyboardInterrupt(), None)

    out, err = capsys.readouterr()
    assert out == ""
    assert err == "KeyboardInterrupt\n"


def test_bound_context_is_added_to_stdlib_records(
    capsys: pytest.CaptureFixture[str],
):
    setup_logging()

    with structlog.contextvars.bound_contextvars(broker="atpx"):
        logging.getLogger("zmqtt.client").warning("Reconnect failed")

    [line] = _json_lines(capsys)
    assert line["broker"] == "atpx"


@pytest.mark.parametrize("level", ["WARNING", "warning", "WARN"])
def test_log_level_drops_records_below_it(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, level: str
):
    monkeypatch.setenv("LOG_LEVEL", level)
    setup_logging()

    logging.getLogger("a").info("dropped")
    structlog.get_logger("b").info("dropped")
    logging.getLogger("c").warning("kept")

    assert [line["message"] for line in _json_lines(capsys)] == ["kept"]


def test_unknown_log_level_is_refused(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("LOG_LEVEL", "VERBOSE")

    with pytest.raises(
        ValueError,
        match=re.escape(
            "LOG_LEVEL is 'VERBOSE', not one of "
            "CRITICAL, FATAL, ERROR, WARN, WARNING, INFO, DEBUG, NOTSET"
        ),
    ):
        setup_logging()


def test_unknown_log_format_is_refused(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("LOG_FORMAT", "logfmt")

    with pytest.raises(
        ValueError, match=re.escape("LOG_FORMAT is 'logfmt', not one of json, text")
    ):
        setup_logging()


@pytest.mark.parametrize("log_format", ["text", "TEXT"])
def test_text_format_writes_a_readable_line(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    log_format: str,
):
    monkeypatch.setenv("LOG_FORMAT", log_format)
    setup_logging()

    logging.getLogger("thrs.module").info("Switched %s", "pvt")

    out = capsys.readouterr().out
    assert re.fullmatch(r"\S+Z \[info\s+\] Switched pvt\s+\[thrs\.module\]\n", out), out


def test_terminal_gets_text_by_default(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr("sys.stdout.isatty", lambda: True)
    setup_logging()

    logging.getLogger("thrs.module").info("Switched")

    assert "[info" in capsys.readouterr().out


def test_empty_variables_count_as_unset(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("LOG_LEVEL", "")
    monkeypatch.setenv("LOG_FORMAT", "")
    setup_logging()

    logging.getLogger("a").debug("dropped")
    logging.getLogger("b").info("kept")

    assert [line["message"] for line in _json_lines(capsys)] == ["kept"]


def test_plain_stream_handler_is_replaced(capsys: pytest.CaptureFixture[str]):
    # What basicConfig adds; under pytest, basicConfig itself adds nothing.
    logging.getLogger().addHandler(logging.StreamHandler(sys.stderr))
    setup_logging()

    logging.getLogger("thrs.module").warning("after setup")

    out, err = capsys.readouterr()
    assert [json.loads(line)["message"] for line in out.splitlines()] == ["after setup"]
    assert err == ""


def test_second_call_replaces_the_first_and_keeps_other_handlers(
    capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
):
    setup_logging()
    setup_logging()

    logging.getLogger("thrs.module").info("Switched")

    assert len(_json_lines(capsys)) == 1
    assert caplog.messages == ["Switched"]

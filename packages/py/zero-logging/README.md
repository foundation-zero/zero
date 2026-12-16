# zero-logging

One log setup for every Python service. Call it once at start, before the
first log record:

```python
from zero_logging import setup_logging

setup_logging()
```

Log through structlog's typed logger, with context in fields rather than in
the message. `structlog.get_logger()` is typed `Any`; this one is the
`BoundLogger` that `setup_logging()` configures:

```python
import structlog

logger = structlog.stdlib.get_logger(__name__)
logger.info("Switched mode", module="pvt", mode="automatic")
```

Every record in the process then goes to stdout, one JSON line each: the
service's own `logging` and `structlog` loggers and third-party ones such as
zmqtt. A logger that brings its own handler and doesn't propagate (uvicorn's
default config, FastStream's default loggers) is not covered: start uvicorn
with `log_config=None`, and give FastStream brokers and apps
`logger=logging.getLogger(f"{__name__}.faststream")`. Not `faststream` or a
name under it: their records end at FastStream's own text handler and never
reach ours.

```json
{"timestamp": "2026-12-16T10:31:02.123Z", "level": "info", "logger": "thrs.module", "message": "Switched mode", "module": "pvt", "mode": "automatic"}
```

- `level` is lowercase; Loki derives `detected_level` from it.
- `exception` holds the traceback as one string, when there is one. An
  uncaught exception is logged too, as `critical`; from a thread other than the
  main one with its `thread_name`.
- The fields of a `structlog` event, a stdlib call's `extra=`, and anything
  bound with `structlog.contextvars` are added as fields; an `extra=` can't
  replace `timestamp`, `level` or `logger`. Don't name a field `message` or
  `event`: either replaces the message.
- `stack_info=True` adds the stack as `stack`.

| Variable | Values | Default |
| --- | --- | --- |
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`, or another name the stdlib knows (`WARN`, `FATAL`, `NOTSET`) | `INFO` |
| `LOG_FORMAT` | `json`, `text` | `text` on a terminal, `json` otherwise |

Both take any case, and an empty value counts as unset; an unknown value fails
`setup_logging()`. It replaces any plain `StreamHandler` on the root logger,
such as the one `basicConfig` adds, so calling it again replaces the earlier
setup.

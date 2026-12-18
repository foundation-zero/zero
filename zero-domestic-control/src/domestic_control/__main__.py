import contextlib
import signal

from pydantic_settings import CliApp
from zero_logging import setup_logging

# Lazy, so that an error in the settings it reads on import is logged as JSON.
lazy from .cli import DomesticControl


def run() -> None:
    setup_logging()
    # As PID 1, SIGTERM is ignored unless handled.
    signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))
    with contextlib.suppress(KeyboardInterrupt):
        CliApp.run(DomesticControl)


if __name__ == "__main__":
    run()

import contextlib
import signal

from pydantic_settings import CliApp
from zero_logging import setup_logging

from zero_alert_forwarder.cli import ZeroAlertForwarder

if __name__ == "__main__":
    setup_logging()
    # As PID 1, SIGTERM is ignored unless handled.
    signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))
    with contextlib.suppress(KeyboardInterrupt):
        CliApp.run(ZeroAlertForwarder)

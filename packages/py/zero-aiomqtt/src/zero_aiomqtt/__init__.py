"""Reconnecting stand-in for ``aiomqtt.Client`` 2.x."""

from zero_aiomqtt.client import KEEPALIVE_SECONDS, Client, exit_with_reason

__all__ = ["KEEPALIVE_SECONDS", "Client", "exit_with_reason"]

import asyncio
from datetime import timedelta

import structlog

from zero_alert_forwarder.alarm_list import AlarmList
from zero_alert_forwarder.alert import Alert, AlertPriority, AlertUpdate
from zero_alert_forwarder.ntfy import Notifier
from zero_alert_forwarder.source import AlertSource

logger = structlog.stdlib.get_logger(__name__)


class Forwarder:
    def __init__(
        self,
        source: AlertSource,
        notifier: Notifier,
        min_priority: AlertPriority,
        updates: set[AlertUpdate],
        attempts: int,
        retry_delay: timedelta,
        alarms: AlarmList | None = None,
    ) -> None:
        self._source = source
        self._notifier = notifier
        self._min_rank = min_priority.rank
        self._updates = updates
        self._attempts = attempts
        self._retry_delay = retry_delay
        self._alarms = alarms

    async def run(self) -> None:
        async for alert in self._source.alerts():
            if self._alarms:
                self._alarms.apply(alert)
            if self._wanted(alert):
                await self._forward(alert)

    def _wanted(self, alert: Alert) -> bool:
        return alert.update in self._updates and alert.priority.rank >= self._min_rank

    async def _forward(self, alert: Alert) -> None:
        for attempt in range(1, self._attempts + 1):
            try:
                await self._notifier.notify(alert)
            except Exception:
                logger.exception(
                    "Forwarding alert failed",
                    alert_id=alert.id,
                    attempt=attempt,
                    attempts=self._attempts,
                )
                if attempt < self._attempts:
                    await asyncio.sleep(self._retry_delay.total_seconds())
            else:
                logger.info(
                    "Alert forwarded", alert_id=alert.id, description=alert.description
                )
                return
        logger.error(
            "Gave up on alert", alert_id=alert.id, description=alert.description
        )

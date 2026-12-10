from datetime import UTC, datetime
from typing import Any

from zero_alert_forwarder.alert import Alert, AlertPriority, AlertUpdate


def make_alert(
    alert_id: int = 1,
    priority: AlertPriority = AlertPriority.ALARM,
    update: AlertUpdate = AlertUpdate.ACTIVATED,
    **fields: Any,
) -> Alert:
    return Alert(
        id=alert_id,
        event_time=fields.pop("event_time", datetime(2026, 10, 22, 17, 0, tzinfo=UTC)),
        priority=priority,
        update=update,
        **fields,
    )

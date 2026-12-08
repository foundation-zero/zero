from unittest.mock import MagicMock

from domestic_control.control import Control


def _control(*connected: bool) -> Control:
    return Control(
        hass=MagicMock(),
        data_sink=MagicMock(),
        ac_client=MagicMock(),
        ventilation_client=MagicMock(),
        av_client=MagicMock(),
        ac_modbus_client=MagicMock(),
        ventilation_modbus_client=MagicMock(),
        mqtt_clients=[MagicMock(connected=state) for state in connected],
    )


def test_ready_only_while_every_mqtt_client_is_connected():
    assert _control(True, True, True, True).ready()
    assert not _control(True, True, False, True).ready()

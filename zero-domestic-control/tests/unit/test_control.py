from unittest.mock import MagicMock

from domestic_control.control import Control


def _control(ac: bool, ventilation: bool, av: bool, data: bool) -> Control:
    return Control(
        hass=MagicMock(),
        data_sink=MagicMock(),
        ac_client=MagicMock(connected=ac),
        ventilation_client=MagicMock(connected=ventilation),
        av_client=MagicMock(connected=av),
        data_client=MagicMock(connected=data),
        ac_modbus_client=MagicMock(),
        ventilation_modbus_client=MagicMock(),
    )


def test_ready_only_while_every_mqtt_client_is_connected():
    assert _control(True, True, True, True).ready()
    assert not _control(True, True, False, True).ready()

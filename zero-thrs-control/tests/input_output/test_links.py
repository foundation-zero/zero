import pytest

from thrs.control.modules.drives.io import DrivesSensorValues
from thrs.input_output.links import link_path


def test_link_path_gives_the_path_of_the_field_a_link_reads():
    def link(values: DrivesSensorValues) -> object:
        return values.drives_temperature_supply.temperature

    assert link_path(link) == "drives_temperature_supply.temperature"


def test_link_path_refuses_a_link_that_reads_no_field():
    def not_a_field(_values: DrivesSensorValues) -> object:
        return 1.0

    with pytest.raises(TypeError, match="Not a field"):
        link_path(not_a_field)

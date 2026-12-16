import importlib
import pkgutil
from typing import Any

import pytest

import thrs.control.modules
from thrs.control.controller_set import ControllerSet


def _sets() -> list[type[ControllerSet[Any, Any, Any, Any]]]:
    for module in pkgutil.walk_packages(
        thrs.control.modules.__path__, f"{thrs.control.modules.__name__}."
    ):
        importlib.import_module(module.name)
    # Each module's controllers subclass ControllerSet; its control subclasses those.
    return [
        cls
        for controllers in ControllerSet.__subclasses__()
        if controllers.__module__.startswith(thrs.control.modules.__name__)
        for cls in controllers.__subclasses__()
    ]


@pytest.mark.parametrize("controller_set", _sets(), ids=lambda cls: cls.__name__)
def test_each_controller_of_a_set_has_its_controller_state_field(
    controller_set: type[ControllerSet[Any, Any, Any, Any]],
):
    module = importlib.import_module(controller_set.__module__)
    state = getattr(
        module, controller_set.__name__.removesuffix("Control") + "ControllerState"
    )
    declared = {
        name: value.links
        for name, value in vars(controller_set).items()
        if hasattr(value, "values_field")
    }

    published = {
        name: state.model_fields[name].json_schema_extra["links"]
        for name in declared
        if name in state.model_fields
    }
    assert published == declared

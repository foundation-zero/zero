import importlib.util
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

from thrs.control.modules.dhw import control as dhw_control
from thrs.control.modules.pvt import group as pvt_group

MODULE_FACTS = (
    Path(__file__).parents[2] / "docs/skills/thrs-module-manual/scripts/module_facts.py"
)


@pytest.fixture
def module_facts() -> ModuleType:
    spec = importlib.util.spec_from_file_location("module_facts", MODULE_FACTS)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def edit_source(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> Callable[[ModuleType, str, str], None]:
    def edit(module: ModuleType, old: str, new: str) -> None:
        assert module.__file__ is not None
        source = Path(module.__file__).read_text()
        assert old in source
        edited = tmp_path / Path(module.__file__).name
        edited.write_text(source.replace(old, new))
        monkeypatch.setattr(module, "__file__", str(edited))

    return edit


def test_fingerprint_is_stable(module_facts: ModuleType):
    assert module_facts.fingerprint("dhw") == module_facts.fingerprint("dhw")


def test_changed_constant_of_a_sub_control_changes_fingerprint(
    module_facts: ModuleType, edit_source: Callable[[ModuleType, str, str], None]
):
    before = module_facts.fingerprint("pvt")

    edit_source(
        pvt_group,
        "RECOVERY_MIX_UPPER_BOUND: Ratio = 0.2",
        "RECOVERY_MIX_UPPER_BOUND: Ratio = 0.4",
    )

    assert module_facts.fingerprint("pvt") != before


def test_changed_control_loop_check_changes_fingerprint(
    module_facts: ModuleType, edit_source: Callable[[ModuleType, str, str], None]
):
    before = module_facts.fingerprint("dhw")

    edit_source(
        dhw_control,
        "shortfall.total_seconds() < self._parameters.boosting_stall_window",
        "shortfall.total_seconds() <= self._parameters.boosting_stall_window",
    )

    assert module_facts.fingerprint("dhw") != before


def test_changed_helper_class_changes_fingerprint(
    module_facts: ModuleType, edit_source: Callable[[ModuleType, str, str], None]
):
    before = module_facts.fingerprint("dhw")

    edit_source(dhw_control, "and tank.enabled\n", "")

    assert module_facts.fingerprint("dhw") != before

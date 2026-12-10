import importlib
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

SCRIPTS = Path(__file__).parents[2] / "docs/skills/thrs-module-manual/scripts"
MANUALS = Path(__file__).parents[3] / "zero-ui/src/modules/thrapp/documentation"


@pytest.fixture
def scripts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))


@pytest.mark.parametrize(
    "manual", sorted(MANUALS.glob("*.html")), ids=lambda path: path.stem
)
def test_published_manual_matches_control_version(manual: Path, scripts: None):
    manual_version = importlib.import_module("manual_version")
    module_facts = importlib.import_module("module_facts")

    module_name, stamped = manual_version.read_stamp(manual)
    current = module_facts.fingerprint(module_name)

    assert stamped == current, (
        f"{manual.name} describes control version {stamped}, but {module_name} is "
        f"now at {current}. Refresh it with the thrs-module-manual skill, or run "
        f"`just manual_stamp {module_name}` if it is still accurate."
    )


@pytest.mark.parametrize(
    "manual", sorted(MANUALS.glob("*.html")), ids=lambda path: path.stem
)
def test_published_diagram_matches_manual(manual: Path, scripts: None):
    manual_diagram = importlib.import_module("manual_diagram")

    assert manual_diagram.is_diagram_current(manual), (
        f"{manual.stem}.svg does not match {manual.name}'s diagram block: it is "
        f"missing, out of date, or left over from a removed diagram. Render it with `just manual {manual.stem}` and publish it with "
        f"`just manual_publish {manual.stem}`."
    )


@pytest.mark.parametrize(
    "manual", sorted(MANUALS.glob("*.html")), ids=lambda path: path.stem
)
def test_published_diagram_is_one_the_state_cards_draw(manual: Path, scripts: None):
    manual_diagram = importlib.import_module("manual_diagram")
    state_diagram = importlib.import_module("state_diagram")

    if (source := manual_diagram.diagram_source(manual.read_text())) is None:
        return
    try:
        state_diagram.read_state_diagrams(source)
    except state_diagram.UnsupportedDiagramError as unsupported:
        pytest.fail(
            f"The state cards cannot draw {manual.name}'s diagram: it has {unsupported}. "
            "Keep to the syntax in the thrs-module-manual skill's references/template.md."
        )


@pytest.mark.parametrize(
    "diagram", sorted(MANUALS.glob("*.svg")), ids=lambda path: path.stem
)
def test_published_diagram_is_well_formed_xml(diagram: Path):
    ET.fromstring(diagram.read_text())  # noqa: S314

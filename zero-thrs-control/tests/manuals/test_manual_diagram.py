import base64
import importlib
import io
import re
from pathlib import Path
from types import ModuleType

import pytest

SCRIPTS = Path(__file__).parents[2] / "docs/skills/thrs-module-manual/scripts"
SOURCE = "stateDiagram-v2\n  [*] --> idle"
SVG = '<svg id="manual-diagram" width="100%"><g></g></svg>'


@pytest.fixture
def manual_diagram(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    return importlib.import_module("manual_diagram")


def manual(source: str) -> str:
    return f'<h2>Boosting</h2><figure class="diagram"><pre class="mermaid">\n{source}\n</pre></figure>'


def test_diagram_source_is_the_trimmed_mermaid_block(manual_diagram: ModuleType):
    assert manual_diagram.diagram_source(manual(SOURCE)) == SOURCE
    assert manual_diagram.diagram_source("<h2>Tuning</h2>") is None


def test_with_diagram_replaces_the_mermaid_block(manual_diagram: ModuleType):
    assert manual_diagram.with_diagram(manual(SOURCE), r"<svg>\1</svg>") == (
        r'<h2>Boosting</h2><figure class="diagram"><svg>\1</svg></figure>'
    )


@pytest.mark.parametrize(
    ("rendered_from", "current"),
    [(SOURCE, True), (f"{SOURCE}\n  idle --> busy", False)],
)
def test_diagram_is_current_only_when_rendered_from_the_manual(
    manual_diagram: ModuleType, tmp_path: Path, rendered_from: str, current: bool
):
    page = tmp_path / "dhw.html"
    page.write_text(manual(SOURCE))
    (tmp_path / "dhw.svg").write_text(manual_diagram.stamp_diagram(SVG, rendered_from))

    assert manual_diagram.is_diagram_current(page) is current


def test_manual_without_a_diagram_is_current_only_without_an_svg(
    manual_diagram: ModuleType, tmp_path: Path
):
    page = tmp_path / "dc.html"
    page.write_text("<h2>How it regulates</h2>")
    assert manual_diagram.is_diagram_current(page)

    (tmp_path / "dc.svg").write_text(manual_diagram.stamp_diagram(SVG, SOURCE))
    assert not manual_diagram.is_diagram_current(page)


def test_diagram_is_not_current_when_missing_or_unstamped(
    manual_diagram: ModuleType, tmp_path: Path
):
    page = tmp_path / "dhw.html"
    page.write_text(manual(SOURCE))
    assert not manual_diagram.is_diagram_current(page)

    (tmp_path / "dhw.svg").write_text(SVG)
    assert not manual_diagram.is_diagram_current(page)


@pytest.mark.parametrize(
    "drawn_from",
    ["MANUAL_DIAGRAM", "STATE_DIAGRAM", "STATE_CARDS", "DIAGRAM_CSS", "BASE_CSS"],
)
def test_diagram_is_not_current_after_a_change_to_what_draws_it(
    manual_diagram: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    drawn_from: str,
):
    file = tmp_path / "drawn-from"
    file.write_text(".state { border-radius: 12px; }")
    monkeypatch.setattr(manual_diagram, drawn_from, file)
    page = tmp_path / "dhw.html"
    page.write_text(manual(SOURCE))
    (tmp_path / "dhw.svg").write_text(manual_diagram.stamp_diagram(SVG, SOURCE))

    file.write_text(".state { border-radius: 4px; }")

    assert not manual_diagram.is_diagram_current(page)


def test_diagram_is_not_current_after_a_viewport_change(
    manual_diagram: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    page = tmp_path / "dhw.html"
    page.write_text(manual(SOURCE))
    (tmp_path / "dhw.svg").write_text(manual_diagram.stamp_diagram(SVG, SOURCE))

    monkeypatch.setattr(manual_diagram, "SCREEN", {"width": 1024, "height": 900})

    assert not manual_diagram.is_diagram_current(page)


def test_diagram_is_not_current_after_a_font_family_change(
    manual_diagram: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    page = tmp_path / "dhw.html"
    page.write_text(manual(SOURCE))
    (tmp_path / "dhw.svg").write_text(manual_diagram.stamp_diagram(SVG, SOURCE))

    monkeypatch.setattr(
        manual_diagram,
        "FONT_FILES",
        {
            ("Roboto", style): file
            for (_, style), file in manual_diagram.FONT_FILES.items()
        },
    )

    assert not manual_diagram.is_diagram_current(page)


def test_missing_characters_are_those_the_label_font_lacks(manual_diagram: ModuleType):
    labels = [
        ('"Manual Diagram Urbanist", Urbanist, sans-serif', "Boosting Δ"),
        ('"Manual Diagram Inter", Inter, sans-serif', "Δ ≥ 5 °C"),
    ]

    assert manual_diagram.missing_characters(labels) == [
        "'Δ' in 'Boosting Δ' (Manual Diagram Urbanist)"
    ]


def test_embedded_fonts_cover_every_character_of_the_diagram(
    manual_diagram: ModuleType,
):
    source = "stateDiagram-v2\n  idle --> boosting: supply &gt; 5 °C"

    svg = manual_diagram.with_embedded_fonts(SVG, source)

    fonts = re.findall(r"base64,([A-Za-z0-9+/=]+)", svg)
    drawn = "idle--> boosting: supply > 5 °C•"
    assert svg.startswith('<svg id="manual-diagram" width="100%"><style>@font-face')
    assert len(fonts) == len(manual_diagram.EMBEDDED_FONTS)
    for font in fonts:
        characters = manual_diagram.font_characters(io.BytesIO(base64.b64decode(font)))
        assert set(map(ord, drawn)) <= characters

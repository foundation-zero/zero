import importlib
from pathlib import Path
from types import ModuleType

import pytest

SCRIPTS = Path(__file__).parents[2] / "docs/skills/thrs-module-manual/scripts"

PVT = """stateDiagram-v2
  direction LR

  state "Idle" as idle
  idle : <b>On entry</b>
  idle : • set the mix valve to 20 %
  idle : <b>On exit</b>
  idle : • start the pump

  state "Warmup" as warmup
  warmup : <b>On entry</b>
  warmup : • run the pump at the group&#39;s minimum duty point

  state "Recovery" as recovery

  [*] --> idle
  idle --> warmup : the warmest string temperature rises<br/>above recovery_activation_string_temperature
  warmup --> recovery : the mix valve<br/>opens beyond 20 %
  recovery --> warmup : the mix valve<br/>closes below 5 %
  warmup --> idle : the return falls below<br/>minimum_return_temperature
  recovery --> idle : the return falls below<br/>minimum_return_temperature

  class idle Idle
  class warmup BoostingLow
  class recovery Using"""


@pytest.fixture
def state_diagram(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    return importlib.import_module("state_diagram")


def test_reads_the_states_their_actions_and_the_transitions(state_diagram: ModuleType):
    diagram = state_diagram.read_state_diagram(PVT)

    assert diagram.initial == "idle"
    assert [state.id for state in diagram.states] == ["idle", "warmup", "recovery"]
    assert diagram.states[0].model_dump(by_alias=True) == {
        "id": "idle",
        "title": "Idle",
        "mode": "Idle",
        "sections": [
            {"heading": "On entry", "items": ["set the mix valve to 20 %"]},
            {"heading": "On exit", "items": ["start the pump"]},
        ],
    }
    assert diagram.states[1].sections[0].items == [
        "run the pump at the group's minimum duty point"
    ]
    assert diagram.transitions[0].model_dump() == {
        "start": "idle",
        "end": "warmup",
        "label": [
            "the warmest string temperature rises",
            "above recovery_activation_string_temperature",
        ],
    }


def test_keeps_the_comparison_signs_in_a_condition(state_diagram: ModuleType):
    diagram = state_diagram.read_state_diagram(
        "stateDiagram-v2\n"
        '  state "A &amp; B" as a\n'
        "  a : • hold the supply &lt; 60 °C and &gt; 5 °C\n"
        "  a --> b : the supply &lt; 60 °C<br/>and the return &gt; 5 °C"
    )

    assert diagram.states[0].title == "A & B"
    assert diagram.states[0].sections[0].items == ["hold the supply < 60 °C and > 5 °C"]
    assert diagram.transitions[0].label == [
        "the supply < 60 °C",
        "and the return > 5 °C",
    ]


def test_puts_the_initial_state_first(state_diagram: ModuleType):
    diagram = state_diagram.read_state_diagram(
        'stateDiagram-v2\n  state "A" as a\n  state "B" as b\n  [*] --> b\n  b --> a'
    )

    assert [state.id for state in diagram.states] == ["b", "a"]


@pytest.mark.parametrize(
    ("line", "problem"),
    [
        ('state "A" as a {', 'unsupported line "state "A" as a {"'),
        ("a --> [*]", 'a final state, "a --> [*]"'),
        ("a --> a", "a transition from a to itself"),
        ("note right of a : x", 'unsupported line "note right of a : x"'),
        ("a --> b\n  a --> b", "two transitions from a to b"),
        ("[*] --> a\n  [*] --> b", "more than one start marker: a, b"),
        ("direction LR", "no states"),
    ],
    ids=["nested", "final", "self", "note", "duplicate", "two starts", "empty"],
)
def test_refuses_a_diagram_the_cards_cannot_draw_and_says_why(
    state_diagram: ModuleType, line: str, problem: str
):
    with pytest.raises(state_diagram.UnsupportedDiagramError) as refused:
        state_diagram.read_state_diagram(f"stateDiagram-v2\n  {line}")

    assert str(refused.value) == problem


def test_routes_rightward_transitions_above_and_leftward_ones_below_in_lanes(
    state_diagram: ModuleType,
):
    edges = state_diagram.plan_edges(state_diagram.read_state_diagram(PVT))

    assert [
        (edge.start, edge.end, edge.side, edge.lane, edge.start_port, edge.end_port)
        for edge in edges
    ] == [
        # To the right, above the states, in one lane: they do not overlap.
        ("idle", "warmup", "top", 0, 1 / 2, 1 / 3),
        ("warmup", "recovery", "top", 0, 2 / 3, 1 / 2),
        # To the left, below; the longest one in the outer lane, attached outermost.
        ("recovery", "warmup", "bottom", 0, 1 / 3, 2 / 3),
        ("warmup", "idle", "bottom", 0, 1 / 3, 2 / 3),
        ("recovery", "idle", "bottom", 1, 2 / 3, 1 / 3),
    ]


def test_serialises_an_edge_as_the_drawing_reads_it(state_diagram: ModuleType):
    [edge, *_] = state_diagram.plan_edges(state_diagram.read_state_diagram(PVT))

    assert set(edge.model_dump(by_alias=True)) == {
        "start",
        "end",
        "label",
        "side",
        "lane",
        "startPort",
        "endPort",
    }


TWO_MACHINES = """stateDiagram-v2
  state "Shore power" as shorepower {
    state "Idle" as shore_idle
    [*] --> shore_idle
    shore_idle --> shore_recovery : a converter online
  }

  state "Propulsion drives" as propulsion {
    [*] --> idle
    idle --> recovery : a pod in Propulsion
    class recovery Using
  }

  class shore_idle,idle Idle"""


def test_reads_each_composite_state_as_a_machine(state_diagram: ModuleType):
    shorepower, propulsion = state_diagram.read_state_diagrams(TWO_MACHINES)

    assert (shorepower.title, shorepower.initial) == ("Shore power", "shore_idle")
    assert [state.id for state in shorepower.states] == ["shore_idle", "shore_recovery"]
    assert (propulsion.title, propulsion.initial) == ("Propulsion drives", "idle")
    assert [(state.id, state.mode) for state in propulsion.states] == [
        ("idle", "Idle"),
        ("recovery", "Using"),
    ]
    assert shorepower.states[0].mode == "Idle"


def test_reads_a_diagram_without_composite_states_as_one_untitled_machine(
    state_diagram: ModuleType,
):
    [diagram] = state_diagram.read_state_diagrams(PVT)

    assert diagram.title is None
    assert [state.id for state in diagram.states] == ["idle", "warmup", "recovery"]


@pytest.mark.parametrize(
    ("extra", "problem"),
    [
        (
            'state "C" as c {\n  idle --> shore_idle : x\n}',
            "a state in two machines, or a transition between them",
        ),
        (
            'state "Stray" as stray',
            'a line outside the machines, "state "Stray" as stray"',
        ),
        ("class missing Idle", "a class for missing, which no machine has"),
    ],
    ids=["between machines", "outside", "unknown class"],
)
def test_refuses_machines_the_cards_cannot_draw_and_says_why(
    state_diagram: ModuleType, extra: str, problem: str
):
    with pytest.raises(state_diagram.UnsupportedDiagramError) as refused:
        state_diagram.read_state_diagrams(f"{TWO_MACHINES}\n  {extra}")

    assert str(refused.value) == problem

"""A manual's state diagram as the state cards draw it.

The manual's figure is written in Mermaid's `stateDiagram-v2` syntax, and drawn as
the Documentation page's Figma design has it: the states in a row as cards,
transitions to the right routed above the row and transitions to the left below
it, in lanes. A module that runs several machines writes each as a composite
state, and each is drawn as its own row under its name. This reads the subset of
the syntax the manuals use and plans the routes; `assets/state-cards.js` draws
and measures the cards in Chromium.
"""

import html
import re
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

_INITIAL = "[*]"
_IGNORED = re.compile(r"^(?:$|stateDiagram-v2$|direction\s+\w+$|%%)")
_STATE = re.compile(r'^state\s+"(?P<title>[^"]+)"\s+as\s+(?P<id>\w+)$')
_MACHINE = re.compile(
    r'^[ \t]*state\s+"(?P<title>[^"]+)"\s+as\s+\w+\s*\{[ \t]*\n(?P<body>.*?)^[ \t]*\}[ \t]*$',
    re.MULTILINE | re.DOTALL,
)
_TRANSITION = re.compile(
    r"^(?P<start>\[\*\]|\w+)\s*-->\s*(?P<end>\[\*\]|\w+)(?:\s*:\s*(?P<label>.+))?$"
)
_DESCRIPTION = re.compile(r"^(?P<id>\w+)\s*:\s*(?P<text>.+)$")
_CLASS = re.compile(r"^class\s+(?P<ids>[\w,]+)\s+(?P<mode>\w+)$")
_HEADING = re.compile(r"^<b>(?P<heading>.*)</b>$")
_LINE_BREAK = re.compile(r"<br\s*/?>")
_TAG = re.compile(r"<[^>]+>")
_BULLET = re.compile(r"^•\s*")


class UnsupportedDiagramError(ValueError):
    """A diagram using syntax the state cards do not draw."""


class Drawn(BaseModel):
    """Serialised in camelCase, as `assets/state-cards.js` reads it."""

    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True)


class Section(Drawn):
    heading: str | None = None
    items: list[str] = []


class State(Drawn):
    id: str
    title: str
    mode: str | None = Field(
        default=None,
        description="The mode its badge is coloured as, from the diagram's "
        "`class <state> <ModeBadgeMode>` line.",
    )
    sections: list[Section] = []


class Transition(Drawn):
    start: str
    end: str
    label: list[str] = Field(
        description="The label's lines, split where the source has `<br/>`."
    )


class StateDiagram(Drawn):
    """One machine: its states in a row, and the transitions between them."""

    title: str | None = Field(
        default=None,
        description="The machine's name, from its composite state; none when the "
        "module runs one machine.",
    )
    initial: str | None
    states: list[State] = Field(
        description="In drawing order, left to right: the initial state first, "
        "then as declared."
    )
    transitions: list[Transition]


class Side(StrEnum):
    TOP = "top"
    BOTTOM = "bottom"


class Edge(Transition):
    """A transition with its route: above the row of states when it runs right, below when left."""

    side: Side
    lane: int = Field(description="Its lane on its side; 0 is nearest the states.")
    start_port: float = Field(
        description="Where it leaves its start state, as a fraction of the state's width."
    )
    end_port: float = Field(
        description="Where it enters its end state, as a fraction of the state's width."
    )


def _plain(text: str) -> str:
    # The source's own markup goes first: once unescaped, a `&lt;` or `&gt;` in a
    # condition would read as the edge of a tag.
    return html.unescape(_TAG.sub("", text)).strip()


def read_state_diagrams(source: str) -> list[StateDiagram]:
    """Reads a diagram's machines, or raises UnsupportedDiagramError saying why the cards cannot draw it.

    A diagram without composite states is one machine. With them, each composite
    state is a machine, and only comments and `class` lines may stand outside them.
    """
    machines = list(_MACHINE.finditer(source))
    if not machines:
        return [read_state_diagram(source)]

    outside = [
        statement
        for statement in (
            line.strip() for line in _MACHINE.sub("", source).splitlines()
        )
        if not _IGNORED.match(statement)
    ]
    diagrams = [
        read_state_diagram(
            "\n".join(
                statement
                for statement in machine["body"].splitlines()
                if not _CLASS.match(statement.strip())
            ),
            _plain(machine["title"]),
        )
        for machine in machines
    ]
    states = {state.id: state for diagram in diagrams for state in diagram.states}
    if len(states) < sum(len(diagram.states) for diagram in diagrams):
        raise UnsupportedDiagramError(
            "a state in two machines, or a transition between them"
        )
    for statement in outside + [
        statement.strip()
        for machine in machines
        for statement in machine["body"].splitlines()
        if _CLASS.match(statement.strip())
    ]:
        found = _CLASS.match(statement)
        if not found:
            raise UnsupportedDiagramError(f'a line outside the machines, "{statement}"')
        for state_id in found["ids"].split(","):
            if state_id not in states:
                raise UnsupportedDiagramError(
                    f"a class for {state_id}, which no machine has"
                )
            states[state_id].mode = found["mode"]
    return diagrams


def read_state_diagram(source: str, title: str | None = None) -> StateDiagram:
    """Reads one machine, or raises UnsupportedDiagramError saying why the cards cannot draw it."""
    states: dict[str, State] = {}
    transitions: list[Transition] = []
    initials: list[str] = []

    def declared(state_id: str) -> State:
        return states.setdefault(state_id, State(id=state_id, title=state_id))

    for line in source.splitlines():
        statement = line.strip()
        if _IGNORED.match(statement):
            continue
        if found := _STATE.match(statement):
            declared(found["id"]).title = _plain(found["title"])
        elif found := _TRANSITION.match(statement):
            start, end = found["start"], found["end"]
            if end == _INITIAL:
                raise UnsupportedDiagramError(f'a final state, "{start} --> [*]"')
            if start == end:
                raise UnsupportedDiagramError(f"a transition from {start} to itself")
            if start == _INITIAL:
                initials.append(declared(end).id)
                continue
            if any(
                transition.start == start and transition.end == end
                for transition in transitions
            ):
                raise UnsupportedDiagramError(f"two transitions from {start} to {end}")
            declared(start)
            declared(end)
            label = [_plain(part) for part in _LINE_BREAK.split(found["label"] or "")]
            transitions.append(
                Transition(start=start, end=end, label=[part for part in label if part])
            )
        elif found := _DESCRIPTION.match(statement):
            sections = declared(found["id"]).sections
            if heading := _HEADING.match(found["text"]):
                sections.append(Section(heading=_plain(heading["heading"])))
            else:
                if not sections:
                    sections.append(Section())
                sections[-1].items.append(_BULLET.sub("", _plain(found["text"])))
        elif found := _CLASS.match(statement):
            for state_id in found["ids"].split(","):
                declared(state_id).mode = found["mode"]
        else:
            raise UnsupportedDiagramError(f'unsupported line "{statement}"')

    if len(initials) > 1:
        raise UnsupportedDiagramError(
            f"more than one start marker: {', '.join(initials)}"
        )
    if not states:
        raise UnsupportedDiagramError("no states")

    initial = initials[0] if initials else None
    ordered = sorted(states.values(), key=lambda state: state.id != initial)
    return StateDiagram(
        title=title, initial=initial, states=ordered, transitions=transitions
    )


class _Route(BaseModel):
    """A transition placed on the row: the positions of its states, and its side."""

    transition: Transition
    start: int
    end: int

    @property
    def side(self) -> Side:
        return Side.TOP if self.start < self.end else Side.BOTTOM

    @property
    def span(self) -> tuple[int, int]:
        return min(self.start, self.end), max(self.start, self.end)

    @property
    def length(self) -> int:
        low, high = self.span
        return high - low

    def crosses(self, span: tuple[int, int]) -> bool:
        low, high = self.span
        return low < span[1] and span[0] < high


def _lanes(routes: list[_Route]) -> list[int]:
    """Each route's lane on its side: the shortest nearest the states, so lines do not cross."""
    lanes = [0] * len(routes)
    for side in Side:
        taken: list[list[tuple[int, int]]] = []
        on_side = [number for number, route in enumerate(routes) if route.side == side]
        for number in sorted(on_side, key=lambda number: routes[number].length):
            route = routes[number]
            lane = next(
                (
                    lane
                    for lane, spans in enumerate(taken)
                    if not any(route.crosses(span) for span in spans)
                ),
                len(taken),
            )
            if lane == len(taken):
                taken.append([])
            taken[lane].append(route.span)
            lanes[number] = lane
    return lanes


class _End(BaseModel):
    """One end of a route, where it attaches to a state."""

    route: int
    starts: bool
    heads_left: bool
    lane: int


def _ports(routes: list[_Route], lanes: list[int]) -> dict[tuple[int, bool], float]:
    """Where each route attaches to its states, by route and whether it is the start.

    On each side of a state, edges heading left attach left of edges heading right;
    and the further out an edge's lane, the further it attaches from the way it
    heads, so its vertical run stays clear of the nearer lanes.
    """
    positions = {position for route in routes for position in (route.start, route.end)}
    ports: dict[tuple[int, bool], float] = {}
    for position in positions:
        for side in Side:
            ends = [
                _End(
                    route=number,
                    starts=starts,
                    heads_left=other < position,
                    lane=lanes[number],
                )
                for number, route in enumerate(routes)
                if route.side == side
                for starts, here, other in (
                    (True, route.start, route.end),
                    (False, route.end, route.start),
                )
                if here == position
            ]
            ends.sort(
                key=lambda end: (
                    not end.heads_left,
                    end.lane if end.heads_left else -end.lane,
                )
            )
            ports |= {
                (end.route, end.starts): (order + 1) / (len(ends) + 1)
                for order, end in enumerate(ends)
            }
    return ports


def plan_edges(diagram: StateDiagram) -> list[Edge]:
    """Routes each transition: its side of the row, its lane there, and where it attaches."""
    position = {state.id: index for index, state in enumerate(diagram.states)}
    routes = [
        _Route(
            transition=transition,
            start=position[transition.start],
            end=position[transition.end],
        )
        for transition in diagram.transitions
    ]
    lanes = _lanes(routes)
    ports = _ports(routes, lanes)
    return [
        Edge(
            **route.transition.model_dump(),
            side=route.side,
            lane=lanes[number],
            start_port=ports[number, True],
            end_port=ports[number, False],
        )
        for number, route in enumerate(routes)
    ]

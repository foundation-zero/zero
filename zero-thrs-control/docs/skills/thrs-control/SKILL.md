---
name: thrs-control
description: >-
  How a zero-thrs-control Control module is built and how to change one safely:
  Control modes on python-statemachine, PID controllers and the injected clock,
  Parameters and their path to zero-ui, alarms, and closed-loop tests on the
  simulation runner. Use when adding or changing control logic, a Control mode,
  a Parameter, a controller or an alarm in any module under
  src/thrs/control/modules, or when writing or reviewing its tests.
---

# Changing a THRS Control module

A Control module drives pumps and valves on board, once per second, unattended.
A change is done when the **closed loop** (control and simulated plant together)
shows the new behaviour and a **mutation check** proves the test would have
caught its absence.

Use the vocabulary of [`GLOSSARY.md`](../../../GLOSSARY.md). Commands run from
`zero-thrs-control`.

## Shape of a module

`src/thrs/control/modules/<module>/`:

- `io.py`: Sensor values, Control values, simulation inputs and outputs. One
  field per Component, annotated with its yard tag and component type. Values
  derived from other fields are read-only `@computed_field`s, rebuilt on every
  read: assigning to one raises and writing into the value it returns is lost.
  Set the fields it derives from.
- `control.py`: the Control mode, the Parameters, the Controller state, the
  `Control` implementation, the alarms and the `<MODULE>_MODULE_DESCRIPTION`
  that `runtime/descriptions/simulation.py` registers.

A module with repeated hardware delegates to a helper control per group
(`dc/converters.py`, `pvt/group.py`). The helper has its own Parameters, which
the parent maps from its own; a new helper Parameter needs both. The parent
publishes the helper's controllers on its own fields through one
`SubControlLinks` per group, declared on its control, which pairs each helper
field those controllers read with the parent's field; a controller that reads
a new helper field needs a pair for it in each group.

`control(sensor_values)` runs once per tick and returns the Control values and
the Controller state. The control keeps its Control values between ticks and
mutates them, so a value nothing writes this tick keeps its last value.

## Time

Every time-dependent decision reads the injected `self._time()`. Under
simulation that clock is the simulation's, which is what makes a test
deterministic and lets an hour of plant time run in seconds.

## Control modes

A module with modes declares them as a `StateChart` (python-statemachine) next
to its control class, with the control as the model. `consumers` has none, and
the `dc` and `pvt` modes combine those of their helper controls' machines:

```python
class _ConvertersStateMachine(StateChart["ConvertersControl"]):
    catch_errors_as_events = False

    idle = State(initial=True, enter="_close_circuit")
    recovery = State(
        enter=["_enable_controllers", "_activate_pump"],
        exit=["_disable_controllers", "_deactivate_pump"],
    )

    check_converters_active = recovery.from_(
        idle, cond="_converter_active"
    ) | idle.from_(recovery, cond="not _converter_active")
```

- **One event per check** that `control()` makes, called as
  `self._state_machine.check_x(sensor_values)`. An event takes the first of its
  transitions whose condition holds, in the order written. In a mode the event
  has no transition from, it does nothing.
- **Conditions and actions are named methods of the control.** Each receives the
  event's arguments it declares: `sensor_values`, or nothing.
- **Conditions are pure.** State changes belong in enter and exit actions or in
  `control()`.
- **`catch_errors_as_events = False`** on every machine, so an error in a
  condition or action raises. The library default swallows it.
- **The machine starts in its initial mode without running that mode's enter
  actions**: the first outputs are the starting values, the Actuated values
  automatic control engages on (`Switching` waits until they are complete), or
  the Initial values for a control built without them. A module that must
  apply its idle outputs from the first tick does so with an `apply_idle`
  self-transition on a first tick that stays idle. A self-transition does run
  exit and enter again.
- The mode is stored in the control's `_state` and published through its `mode`
  property; a parent with helper controls builds its `mode` from theirs.

Order inside `control()` matters: the event fires first, then the per-tick
logic runs in the new mode. Per-tick logic that writes a value an enter action
just set overwrites it in the same tick.

## Controllers

A controller is declared once, as a class attribute of the module's control,
named as its Controller state field. It is declared through the module's
subclass of `ControllerSet` (`control/controller_set.py`), such as
`DrivesControllers`, which the control also subclasses, with the fields it
measures, drives, works towards and is tuned by. The control builds all its controllers in one
call, `self._build_controllers()`, which connects them as declared: a PID
controller to the flow balance branch it feeds, a flow balance to its branches
and pump. A declaration may only refer to one declared before it in the same
control. Each controller reads its Target and tuning from the Parameters on
every tick, so a Parameter change applies on the next tick. A Target picked by
the Control mode is also read when the controllers are built, so build them
after whatever `mode` reads.

- A controller that runs in some modes only is enabled and disabled by their
  enter and exit actions; one that always runs is enabled in `__init__`.
  `enable()` on an enabled controller raises, as does `disable()` on a disabled
  one, so every path into a mode must leave it in the state the mode expects.
- `step()` on a disabled controller does nothing: its actuator keeps the value
  it last had, from the controller or from the control. An enabled one with a
  missing measurement writes its initial output, the actuator's value when the
  control was built. Decide what the actuator should do in those cases and
  write it; the fallback is rarely the answer.
- Each controller is published as a field of the Controller state, named as
  its attribute and annotated with its declaration's `values_field`, so the
  mimic can show its Target, measurement and output, and the fields it links
  to. The control fills those fields with
  `XControllerState.from_controllers(self, parameters=...,
  control_mode=...)`, passing any other component by name;
  `tests/control/test_controller_sets.py` checks every declared controller has
  its field. The Controller state follows the control in `control.py`, as its
  fields read the declarations, so the control's `Control[...]` base names it
  as a string.

## Valves and pumps take time

A valve takes about 90 s to travel, and a pump against a closed valve
saturates its controller. Decide on what the plant reports: valve position
feedback, a measured flow, an extrapolated time to full. A pump starts once the
loop it feeds reads open, and a slot is released once its valves read closed
(`_boosting_loop_open` and `_inlets_closed` in `dhw/control.py`).

## Parameters

A Parameter is a field of the module's Parameters model with a unit type from
`input_output/definitions/units.py`, a default, a description and bounds:

```python
boosting_startup_grace: Annotated[
    Seconds,
    Field(description="Grace period after boosting starts ...", ge=0),
] = 180
```

The description is what the engineer on board reads in zero-ui, so write it for
them: what the value does to the plant, in plain words. Constraints between
Parameters go in a `model_validator`.

After adding, renaming or removing a Parameter or a controller:

1. Update every reader; names change without aliases.
2. `cd ../zero-ui && just generate_mqtt_graphql_queries` regenerates
   `src/modules/thrapp/lib/definitions.generated.ts` from the specs. Commit the
   result.
3. Give a numeric Parameter its kind (`Temperature`, `Flow`, ...) in
   `PARAMETER_KINDS` in `zero-ui/scripts/generate-mqtt-graphql-queries.ts`.
   One that is missing there is shown as a `Ratio`, without an error.
4. The thrapp parameter panels are curated per module
   (`zero-ui/src/modules/thrapp/parameters/modules/<module>/sections/`); add
   the Parameter to the section where the engineer would look for it.

## Alarms

An alarm is a method on the module's `BaseAlarms` subclass, decorated with
`@alarm(code, severity)`, taking the Sensor values, Control values and
Controller state and returning a message or `None`. Codes are unique per
module. An alarm that depends on time reads the module's clock through
`self._time()`, never `datetime.now`, so it follows simulated time in
simulations and tests.

## Tests

Control tests run the **closed loop** through the `runner` fixture in the
module's `tests/modules/<module>/conftest.py`, a typed `SimulationTestRunner`
(`tests/helpers/simulation_runner.py`). `tests/modules/pvt` and
`tests/modules/thrusters` are the models to follow.

- **Change the plant, then observe.** Physics change through
  `runner.update_simulation_inputs(inputs.model_copy(update=...))`; modes are
  reached through their real triggers. Calling `control()` without a tick leaves
  the clock standing still, so integrators and timers never move.
- **Wait on conditions, in simulated time.** `run_until(condition, within=...)`
  for "reaches", `run_until_stable(condition, stable_for=..., within=...)` for
  "settles at" (the first tick inside a band is often an overshoot),
  `ticks_for(duration)` for "stays". Take `within` from a measured run plus
  margin.
- **Assert on what the module publishes:** `control.mode`, the returned Control
  values, the Controller state, `runner.simulation_outputs`.
- **End a scenario with `runner.mode_transitions(key)`** and assert the whole
  sequence. It catches chattering and skipped modes that sampling hides.
- **Mutation check:** break the behaviour under test in `src/`, see the test
  fail, restore the file.
- A test that exposes a control bug is `xfail(strict=True)` with the reason;
  ask the user before fixing the control in the same change.

Logic the FMU cannot model (a timer guard, a sensor dropping out) is tested by
constructing the control with a clock the test advances, as in
`tests/modules/dhw/test_control.py`.

Each module's `test_simulation.py` drives every FMU input to an absurd value
and expects the simulation to fail; inputs the FMU tolerates are listed in the
`ignore` of `simulator_input_field_setters` with the reason. It only tests
something when the loops circulate (pumps on, valves open) and the expected
exception is narrowed to `(ValidationError, FMICallException)`; some modules
still expect a bare `Exception`.

## Before handing over

- `just check` passes.
- `tests/manuals/test_published_manuals.py` fails when a module with a
  published manual changed. If what the manual says is still true,
  `just manual_stamp <module>`; otherwise refresh it with the
  [`thrs-module-manual`](../thrs-module-manual/SKILL.md) skill.
- `tests/modules/<module>/test_io.py` enumerates fields; a new field without a
  yard tag goes in its exclude set.

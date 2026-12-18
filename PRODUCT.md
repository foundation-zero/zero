# Product: Zero UI

> **Draft v1.** Enough context for agents building UI today. To be specified properly in a later
> session. Visual rules are in [DESIGN.md](DESIGN.md); copywriting rules are in [COPY.md](COPY.md).

This file holds what every app in Zero UI shares. An app with its own product description links
to it below; read that file too when you work on that app.

## What it is

Zero UI (`zero-ui/`) is the web front end for S/Y Zero's technical systems. It is one Vue app with
several apps inside it, chosen per deployment with `VITE_INCLUDE_APPS` (`zero-ui/src/apps.ts`):

- **Heat system** (`thrapp`, route `/thrs`; formerly THRS): the thermal system.
  See [its product description](zero-ui/src/modules/thrapp/PRODUCT.md).
- **Loads**: sail and rig loads.
- **Domestic**: rooms and comfort.
- **Power tags**, **Sail system**, **Alarms**, **Conning**, the **simulators** (`thrsim`) and
  links to Grafana.

## Who uses it

1. **Engineers on board** (chief engineer, ETO): the primary users. They know pumps, valves, °C,
   L/min and the yard tags.
2. **The owners' team**: not engineers. A P&ID symbol or yard tag means nothing to them; they need
   the systems explained in words.
3. **IT**: need to see that every system is running, communicating and up to date.

An app's own product description says what each of them does in that app.

## Where it runs

- AMCS touch panels in the Main Technical Space, the mission room and the crew mess: 24",
  1920×1080, touch.
- Desk monitors in the engineers' office, at the helm and in the captain's cabin: 24", 1920×1080.
- Cabin iPads (iPad Pro and iPad Air), both orientations.
- Ashore on ordinary desktops (IT, the team).

Light and dark mode are both in daily use; engine rooms are bright, the bridge at night is dark.

## Principles

1. **Safety first.** A wrong reading or an accidental change to the plant is the worst outcome.
   Clarity beats density, density beats decoration.
2. **The plant's state is never ambiguous**: live vs stale, automatic vs manual, setpoint vs actual.
3. **One system.** Every app looks and behaves alike; a crew member who knows one knows them all.

An app adds its own principles in its product description; they never contradict these.

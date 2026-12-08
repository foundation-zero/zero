# Product: Zero UI

> **Draft v1.** Enough context for agents building UI today. To be specified properly in a later
> session. Visual rules are in [DESIGN.md](DESIGN.md); copywriting rules are in [COPY.md](COPY.md).

## What it is

Zero UI (`zero-ui/`) is the web front end for S/Y Zero's technical systems. It is one Vue app with
several apps inside it, chosen per deployment with `VITE_INCLUDE_APPS` (`zero-ui/src/apps.ts`):

- **Heat system** (`thrapp`, route `/thrs`; formerly THRS): the thermal system, shown as mimics of the
  modules (domestic hot water, PVT, PCM, adsorption, thrusters, drives and shore power, DC
  converters), with their modes, control and monitoring.
- **Loads**: sail and rig loads.
- **Domestic**: rooms and comfort.
- **Power tags**, **Sail system**, the **simulators** (`thrsim`) and links to Grafana.

## Who uses it

1. **Engineers on board** (chief engineer, ETO): the primary users. They know pumps, valves, °C,
   L/min and the yard tags. Tasks: see whether each module is healthy and whether it runs automatic
   or manual; trace a fault across the mimic; change a setpoint safely and see that the plant took
   it; take manual control and hand it back.
2. **The owners' team**: want the yacht energy-efficient without losing comfort. Not engineers: a
   P&ID symbol or yard tag means nothing to them. They need the system explained in words.
3. **IT**: need to see that every system is running, communicating and up to date.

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
4. **Users see "Heat system", never "THRS".** The simulator is the "Heat simulator".
5. **Measure everything.** Data is knowledge. All sensors and actuators report data, so that the
   performance of the system can be analyzed.
6. **No concessions on comfort.** This is a high-end superyacht with no concessions on comfort.

## Energy efficiency

1. **Optimized performance.** The performance of the boat should be tuned for the best possible
   energy efficiency.
2. **Energy insights.** Visualizations clarify energy performance.

# Zero UI

The words users read in zero-ui: the apps, the Heat System's modules and devices, its modes and
states, and the words for its data. Labels use these terms in Title Case (`copy-case` in
[COPY.md](../COPY.md)); sentences use them in sentence case, except where an entry says otherwise.
What a term means in the control domain is in
[zero-thrs-control/GLOSSARY.md](../zero-thrs-control/GLOSSARY.md), linked rather than repeated.

When sources name one thing differently, the higher one wins: a *Decided* name, then the
zero-thrs-control glossary for modes and states, then MQTT topic naming for devices
(`zero-data/dbt/macros/marpower_device_metadata.csv`), then the yard documents, then this
glossary. The order and how to extend this file are in the
[copywriting skill](docs/skills/copywriting/references/glossary.md).

## Language

### Apps

**Heat System**:
The app (`thrapp`, route `/thrs`) and the ship's thermal installation it shows, controls and
explains.
_Decided_: replaces "Heat", "heat app" and "heat system app" (UI); chosen by the product owner,
2026-12.
_Avoid_: THRS, Heat app, Heat (on its own), thermal system

**Heat Simulator**:
The app that runs the Heat System's modules in simulation (`thrsim`).
_Decided_: replaces "THRSIM" and "THRSim" (UI); chosen by the product owner, 2026-12.
_Avoid_: THRSIM, THRSim, Simulation app

**Mimic**:
A module's live diagram of its pipes, devices and values; the first tab of a module.
_Source_: this glossary
_Avoid_: Diagram, Schematic

**Control**:
A module's tab for its Automation Mode, Parameters and manual values.
_Source_: this glossary
_Avoid_: Controls

**Documentation**:
A module's tab with its manual.
_Source_: this glossary

### Modules and loops

**Module**:
One part of the Heat System with its own mimic, such as Domestic Hot Water or the Heat Battery.
_Source_: zero-thrs-control glossary
_Avoid_: Circuit (for a module), Subsystem

**Domestic Hot Water**:
The module that fills and heats the hot water tanks. DHW on labels where space is short.
_Source_: zero-thrs-control glossary (module `dhw`)
_Avoid_: Fresh Water System (a different system, below)

**Heat Battery**:
The module that stores heat in phase change material (PCM) and gives it back.
_Decided_: replaces "PCM" as the module's name (UI); chosen by the product owner, 2026-12. PCM
stays as the abbreviation for the material and on tags.
_Avoid_: PCM (as the module's name), Heat Storage

**PVT**:
The photovoltaic-thermal panels on the biminis, which make electricity and heat. Its parts are
PVT Main Bimini and PVT Owners Bimini.
_Source_: zero-thrs-control glossary (module `pvt`)
_Avoid_: Pvt, PVT Main (without Bimini)

**Thrusters**:
The module that cools the AFT and FWD thrusters and recovers their heat.
_Source_: zero-thrs-control glossary (module `thrusters`)

**Drives and Shore Power**:
The module that cools the propulsion drives and the shore converters and recovers their heat.
_Source_: zero-thrs-control glossary (module `drives`)
_Avoid_: Drives & Shore Power

**DC Converters**:
The module that cools the DC/DC converters and the inverters. Its parts are DC/DC Converters AFT,
DC/DC Converters FWD and Inverters.
_Source_: zero-thrs-control glossary (module `dc`)
_Avoid_: Brightloops, µGrids (as part names)

**Adsorption**:
The module around the adsorption chiller, which makes cooling from heat, and free cooling.
_Source_: zero-thrs-control glossary (module `adsorption`)

**High Temperature Loop**:
The loop that joins the PVT, Thrusters and Heat Battery modules.
_Source_: product owner, 2026-12
_Avoid_: High Temp Loop, HT Loop

**Fresh Water System**:
The pipes, valves and consuming assets, such as sinks and showers, that the hot water goes to.
Not the Domestic Hot Water module.
_Source_: product owner, 2026-12

**Exchange Circuit**:
The module on the other side of a heat exchanger.
_Source_: product owner, 2026-12

**Connecting Circuit**:
Another module, connected to this one by pipes.
_Source_: product owner, 2026-12

**Support Components**:
The expansion tanks and expansion valves that keep a circuit's pressure.
_Source_: product owner, 2026-12

### Modes and states

**Automation Mode**:
Per module, whether the Heat System sends what its automatic control computes or the manual
values: Automatic or Manual. See *Automation mode* in the zero-thrs-control glossary.
_Source_: zero-thrs-control glossary
_Avoid_: Automated Control, Auto Control, Manual Control, Manual Mode, Control Mode

**AMCS Mode**:
Per module, which mode the AMCS is in: AMCS Local, AMCS Manual, AMCS Auto or Advisory Mode. Always
written with "AMCS" in front, so it is never read as the Automation Mode.
_Source_: zero-thrs-control glossary
_Avoid_: Manual, Auto (on their own)

**Advisory Mode**:
The one AMCS Mode in which the AMCS follows the Heat System. When the AMCS leaves it, the state is
"Advisory Mode Off".
_Source_: zero-thrs-control glossary
_Avoid_: External Mode, Advisory Off, Advisory Mode Disabled

**Control Mode**:
The state a module's automatic control is in, such as Filling or Boosting; shown in the
sub-navigation's Mode column. The Manual Automation Mode, or any AMCS Mode other than Advisory
Mode, overrides it.
_Source_: zero-thrs-control glossary; product owner, 2026-12
_Avoid_: AMCS Mode, Automation Mode

**Filling / Not Filling**, **Boosting / Not Boosting**:
A Domestic Hot Water tank's Control Modes. Paired states are written alike.
_Source_: zero-thrs-control glossary (manual skill vocabulary)

**High Temperature Boosting**:
Heating a tank further from the High Temperature Loop. HT Boosting on labels where space is short.
_Source_: zero-thrs-control glossary
_Avoid_: Boosting HT

**Low Temperature Boosting**:
An optional way to preheat tanks from a low temperature source. Not built yet. LT Boosting on
labels where space is short.
_Source_: product owner, 2026-12
_Avoid_: Boosting LT

**Needs Fill / Needs Boost / Standby / In Use / On Temperature / Disabled**:
A Domestic Hot Water tank's states, in the control's own words.
_Source_: zero-thrs-control glossary (manual skill vocabulary)

**Warm-Up**:
A Control Mode. Written as the dictionary writes it; the code keeps `Warmup`.
_Source_: this glossary
_Avoid_: Warmup

### Devices

**Inverter**:
One of the two DC/AC inverters, AFT (05-11-u101) and FWD (05-12-u101).
_Decided_: replaces "µGrid" and "DC/AC converter" (zero-thrs-control glossary, UI); chosen by the
product owner, 2026-12, matching the MQTT topic naming.
_Source_: MQTT topic naming (`inverter`)
_Avoid_: µGrid, uGrid, U-Grid, DC/AC Converter

**DC/DC Converter**:
A converter from one DC voltage to another. Brightloop is its brand, named only in its tooltip.
_Source_: MQTT topic naming (`dc-dc-converter`)
_Avoid_: Brightloop, Brightloops (as names)

**Shore Converter**:
A converter that takes shore power on board. ESI is its brand, named only in its tooltip.
_Source_: MQTT topic naming (`shore-converter`)
_Avoid_: ESI, ESIs, Shore Power Converter

**Switch Valve** and **3-Way Switch Valve**:
Two kinds of valve: a switch valve opens or closes (Open, Transient, Closed); a 3-way switch valve
sends the flow one way or the other (A–AB, B–AB).
_Source_: product owner, 2026-12

**Mix Valve** and **3-Way Mix Valve**:
Two kinds of valve that mix two flows to a set ratio.
_Source_: product owner, 2026-12

**Flow Control Valve**:
A valve whose position sets a flow.
_Source_: manual skill vocabulary
_Avoid_: Flow-Control Valve

**Manual Valve**:
A hand-operated valve. "Manual" in a device's name always means hand-operated, never the Manual
Automation Mode.
_Source_: manual skill vocabulary

**Heat Exchanger**:
A device that passes heat from one circuit to another without mixing them.
_Source_: this glossary
_Avoid_: HEX, Exchanger

**Heat Pump**:
_Source_: this glossary
_Avoid_: Heatpump

**Tank**:
A Domestic Hot Water tank: Tank 1 (AFT), Tank 2 (MID) and Tank 3 (FWD).
_Source_: this glossary
_Avoid_: Boiler, Boiler Tank

**Pump**, **Check Valve**, **Expansion Tank**, **Air Trap Vessel**, **Pyranometer**:
_Source_: this glossary; the yard documents

**Temperature Sensor**, **Flow Sensor**, **Pressure Sensor**, **Level Sensor**, **Level Switch**:
_Source_: this glossary

### Data

**Parameter**:
A value of a module's automatic control that the user can set, on the Control tab.
_Source_: zero-thrs-control glossary; product owner, 2026-12
_Avoid_: Setting, Setpoint (for a parameter)

**Target**:
What a PID controller works towards. A PID controller applies a Parameter as its target, so
"target" is used where the text is about the controller, "Parameter" where it is about what the
user sets.
_Source_: zero-thrs-control glossary

**Setpoint**:
What a device is set to, such as a valve's position or a pump's duty point.
_Source_: zero-thrs-control glossary
_Avoid_: Target (for a device)

**Actual**:
The measured value, beside a setpoint or a target.
_Source_: this glossary
_Avoid_: Measurement, Measure

**Duty Point**:
_Source_: this glossary
_Avoid_: Dutypoint

**Heat Flow**:
_Source_: this glossary
_Avoid_: Heatflow

**Supply Temperature** / **Return Temperature**:
_Source_: this glossary
_Avoid_: Incoming Temperature, Outgoing Temperature

**AFT / FWD**:
Capitals on labels, as marine convention writes them; "aft" and "forward" in sentences.
_Source_: this glossary
_Avoid_: Aft, Fwd., Forward (on labels)

### Abbreviations

Labels keep these; an explanation writes the term out the first time it uses one.

| Abbreviation | Written out |
|---|---|
| AMCS | Alarm, Monitoring and Control System |
| DHW | Domestic Hot Water |
| HT / MT / LT | High / Medium / Low Temperature |
| HVAC | Heating, ventilation and air conditioning |
| PCM | Phase change material |
| PID | Proportional–integral–derivative (controller) |
| PVT | Photovoltaic-thermal |

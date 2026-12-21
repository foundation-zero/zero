# Zero UI

The words users read in zero-ui: the apps, the Heat system's modules and devices, its modes and
states, and the words for its data. Every term is written in sentence case, on labels and in
sentences alike (`copy-case` in [COPY.md](../COPY.md)), unless an entry says otherwise. What a term
means in the control domain is in [zero-thrs-control/GLOSSARY.md](../zero-thrs-control/GLOSSARY.md),
linked rather than repeated.

When sources name one thing differently, the higher one wins: a *Decided* name, then the
zero-thrs-control glossary for modes and states, then MQTT topic naming for a device's type (see
*Device names*), then the mimic legend, then the yard documents, then this glossary. The order and
how to extend this file are in the
[copywriting skill](docs/skills/copywriting/references/glossary.md).

## Language

### Apps

**Heat system**:
The app (`thrapp`, route `/thrs`) and the ship's thermal installation it shows, controls and
explains.
_Decided_: replaces "Heat", "heat app" and "heat system app" (UI); chosen by the product owner,
2026-12.
_Avoid_: THRS, Heat app, Heat (on its own), Thermal system

**Heat simulator**:
The app that runs the Heat system's modules in simulation (`thrsim`).
_Decided_: replaces "THRSIM" and "THRSim" (UI); chosen by the product owner, 2026-12.
_Avoid_: THRSIM, THRSim, Simulation app

**Mimic**:
A module's live diagram of its pipes, devices and values; the first tab of a module.
_Source_: this glossary
_Avoid_: Diagram, Schematic

**Control**:
A module's tab for its Automation mode, parameters and manual values.
_Source_: this glossary
_Avoid_: Controls

**Documentation**:
A module's tab with its manual.
_Source_: this glossary

### Modules and loops

**Module**:
One part of the Heat system with its own mimic, such as Domestic hot water or PCM.
_Source_: zero-thrs-control glossary
_Avoid_: Circuit (for a module), Subsystem

**Domestic hot water**:
The module that fills and heats the hot water tanks. DHW on labels where space is short.
_Source_: zero-thrs-control glossary (module `dhw`)
_Avoid_: Fresh water system (a different system, below)

**PCM**:
The module that stores heat in phase change material and gives it back.
_Decided_: PCM is the module's name; chosen by the product owner, 2026-12.
_Avoid_: Heat storage

**PVT**:
The photovoltaic-thermal panels on the biminis, which make electricity and heat. Its parts are
PVT main bimini and PVT owners bimini.
_Source_: zero-thrs-control glossary (module `pvt`)
_Decided_: main bimini and owners bimini, where the yard's energy recovery diagram (9450001)
writes "FWD Bimini" and "AFT Bimini"; chosen by the product owner, 2026-12.
_Avoid_: Pvt, PVT main (without bimini)

**Thrusters**:
The module that cools the AFT and FWD thrusters and recovers their heat.
_Source_: zero-thrs-control glossary (module `thrusters`)

**Drives and shore power**:
The module that cools the propulsion drives and the shore power converters and recovers their
heat. Its part for the shore power converters is ESIs.
_Source_: zero-thrs-control glossary (module `drives`)
_Avoid_: Drives & shore power

**DC converters**:
The module that cools the DC-DC converters and the DC-AC inverters. Its parts are named by brand,
as asset boxes are: Brightloops AFT, Brightloops FWD and µGrids.
_Source_: zero-thrs-control glossary (module `dc`)

**Adsorption**:
The module around the adsorption chiller, which makes cooling from heat, and free cooling.
_Source_: zero-thrs-control glossary (module `adsorption`)

**High temperature loop**:
The loop that joins the PVT, Thrusters and PCM modules.
_Source_: product owner, 2026-12
_Avoid_: High temp loop, HT loop

**Fresh water system**:
The pipes, valves and consuming assets, such as sinks and showers, that the hot water goes to.
Not the Domestic hot water module.
_Source_: product owner, 2026-12

**Exchange circuit**:
The module on the other side of a heat exchanger.
_Source_: product owner, 2026-12

**Connecting circuit**:
Another module, connected to this one by pipes.
_Source_: product owner, 2026-12

**Support components**:
The expansion tanks and expansion valves that keep a circuit's pressure.
_Source_: product owner, 2026-12

### Modes and states

**Automation mode**:
Per module, whether the Heat system sends what its automatic control computes or the manual
values: Automatic or Manual. See *Automation mode* in the zero-thrs-control glossary.
_Source_: zero-thrs-control glossary
_Avoid_: Automated control, Auto control, Manual control, Manual mode, Control mode

**AMCS mode**:
Per module, which mode the AMCS is in: AMCS local, AMCS manual, AMCS auto or Advisory mode. Always
written with "AMCS" in front, so it is never read as the Automation mode.
_Source_: zero-thrs-control glossary
_Avoid_: Manual, Auto (on their own)

**Advisory mode**:
The one AMCS mode in which the AMCS follows the Heat system. When the AMCS leaves it, the state is
"Advisory mode off".
_Source_: zero-thrs-control glossary
_Avoid_: External mode, Advisory off, Advisory mode disabled

**Control mode**:
The state a module's automatic control is in, such as Filling or Boosting; shown in the
sub-navigation's Mode column. The manual Automation mode, or any AMCS mode other than Advisory
mode, overrides it.
_Source_: zero-thrs-control glossary; product owner, 2026-12
_Avoid_: AMCS mode, Automation mode

**Filling / Not filling**, **Boosting / Not boosting**:
A Domestic hot water tank's Control modes. Paired states are written alike.
_Source_: zero-thrs-control glossary (manual skill vocabulary)

**Heatpump on demand**:
A way to run Domestic hot water: all enabled tanks supply the taps together, the heatpump keeps
them warm continuously and they are topped up while in use. It replaces Sequential operation.
_Source_: product owner, 2026-12-21

**Sequential**:
The way Domestic hot water runs without Heatpump on demand: the tanks take turns filling, boosting
and supplying the taps.
_Source_: product owner, 2026-12-21
_Avoid_: Batch

**Top-up**:
Filling the tanks while they supply the taps, with Heatpump on demand.
_Source_: this glossary

**High temperature boosting**:
Heating a tank further from the High temperature loop. HT boosting on labels where space is short.
_Source_: zero-thrs-control glossary
_Avoid_: Boosting HT

**Low temperature boosting**:
An optional way to preheat tanks from a low temperature source. Not built yet. LT boosting on
labels where space is short.
_Source_: product owner, 2026-12
_Avoid_: Boosting LT

**Needs fill / Needs boost / Standby / In use / On temperature / Disabled**:
A Domestic hot water tank's states, in the control's own words.
_Source_: zero-thrs-control glossary (manual skill vocabulary)

**Warm-up**:
A Control mode. Written as the dictionary writes it; the code keeps `Warmup`.
_Source_: this glossary
_Avoid_: Warmup

### Device names

Every device carries up to six names, each used in its own place:

| Name | Comes from | Shown | DC-DC converter | Propulsion drive | DC-AC inverter | Shore power converter |
|---|---|---|---|---|---|---|
| Yard tag, AMCS tag, MQTT topic | the code | as tags | | | | |
| **Type** | the MQTT topic and the mimic legend | as the title of its info dialog | DC-DC converter | Propulsion drive | DC-AC inverter | Shore power converter |
| **Brand** | the supplier | in the mimic's asset boxes | Brightloop | Aradex | µGrid | ESI |
| **Instance** | the brand plus an addition | for one asset | Brightloop AFT | Aradex | µGrid AFT | ESI 1A |

A type is written in sentence case; a brand keeps the supplier's own spelling (`µGrid`, never
`uGrid` or `U-Grid`); an instance adds position or number in the glossary's words (AFT, FWD, 1A).
_Source_: product owner, 2026-12 (naming example)

### Devices

The names below are the mimic legend's.

**DC-DC converter**:
Type of a converter from one DC voltage to another. Brand Brightloop; instances such as
Brightloop AFT.
_Source_: MQTT topic naming (`dc-dc-converter`)
_Avoid_: DC/DC converter

**DC-AC inverter**:
Type of the two inverters between the DC and AC grids, AFT (05-11-u101) and FWD (05-12-u101).
Brand µGrid; instances µGrid AFT and µGrid FWD.
_Source_: MQTT topic naming (`inverter`); product owner, 2026-12
_Avoid_: DC/AC converter, DC/AC inverter, Inverter (on its own as a type)

**Shore power converter**:
Type of a converter that takes shore power on board. Brand ESI; instances such as ESI 1A.
_Source_: mimic legend; MQTT topic naming (`shore-converter`)
_Avoid_: Shore converter, Shorepower converter

**Propulsion drive**:
Type of the drives that power the propulsion. Brand Aradex.
_Source_: mimic legend; product owner, 2026-12 (naming example)

**Switch valve** and **3-way switch valve**:
Two kinds of valve: a switch valve opens or closes (Open, Transient, Closed); a 3-way switch valve
sends the flow one way or the other (A–AB, B–AB).
_Source_: mimic legend

**Mix valve** and **3-way mix valve**:
Two kinds of valve that mix flows to a set ratio: the standard mix valve and the 3-way mix valve.
_Source_: mimic legend; product owner, 2026-12

**Flow control valve**:
A valve whose position sets a flow.
_Source_: mimic legend
_Avoid_: Flow-control valve

**Manual switch valve**, **Manual 3-way valve**, **Manual flow valve**, **Manual flow control valve**, **Manual pump**:
Hand-operated devices. "Manual" in a device's name always means hand-operated, never the manual
Automation mode.
_Source_: mimic legend

**Check valve**:
A valve that lets the flow pass one way only.
_Source_: mimic legend
_Avoid_: Checkvalve

**Expansion tank** and **Expansion valve**:
Support components that keep a circuit's pressure.
_Source_: mimic legend

**Heat exchanger** and **Pipe heat exchanger**:
Devices that pass heat from one circuit to another without mixing them.
_Source_: mimic legend
_Avoid_: HEX, Exchanger

**Heatpump**:
_Decided_: one word, as the yard's part list writes it; chosen by the product owner, 2026-12.
_Avoid_: Heat pump

**Boiler tank** and **Tank**:
Boiler tank is the type, as the legend names the asset; each one is an instance named Tank 1
(AFT), Tank 2 (MID) or Tank 3 (FWD).
_Source_: mimic legend; product owner, 2026-12
_Avoid_: Boiler (on its own)

**Asset types** in the legend:
Adsorption chiller, DC converters, HVAC, PCM heat battery, Propulsion cooler, Propulsion drive,
PVT, Shore power converter, Thruster. The legend writes them as "Asset - <type>".
_Source_: mimic legend

**Pump**, **Air trap vessel**, **Pyranometer**, **Pressure gauge**:
_Source_: mimic legend

**Temperature sensor**, **Flow sensor**, **Pressure sensor**, **Level sensor**, **Level switch**:
_Source_: mimic legend

### Data

**Parameter**:
A value of a module's automatic control that the user can set, on the Control tab.
_Source_: zero-thrs-control glossary; product owner, 2026-12
_Avoid_: Setting, Setpoint (for a parameter)

**Target**:
What a PID controller works towards. A PID controller applies a parameter as its target, so
"target" is used where the text is about the controller, "parameter" where it is about what the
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

**Duty point**:
_Source_: this glossary
_Avoid_: Dutypoint

**Heat flow**:
_Source_: this glossary
_Avoid_: Heatflow

**Supply temperature** / **Return temperature**:
_Source_: this glossary
_Avoid_: Incoming temperature, Outgoing temperature

**AFT / FWD**:
Capitals on labels, as marine convention writes them; "aft" and "forward" in sentences.
_Source_: this glossary
_Avoid_: Aft, Fwd., Forward (on labels)

### Alarms

**GEA**:
General Engineers Alarm: a call to the engineers, activated in an emergency and revoked per
location. Not an alert priority.
_Source_: yard documents (electrical book 23000987, abbreviations; AMCS functional description
52422003, §6.1.1.2)

### Abbreviations

Labels keep these; an explanation writes the term out the first time it uses one.

| Abbreviation | Written out |
|---|---|
| AMCS | Alarm, monitoring and control system |
| DHW | Domestic hot water |
| GEA | General Engineers Alarm |
| HT / MT / LT | High / medium / low temperature |
| HVAC | Heating, ventilation and air conditioning |
| PCM | Phase change material |
| PID | Proportional–integral–derivative (controller) |
| PVT | Photovoltaic-thermal |

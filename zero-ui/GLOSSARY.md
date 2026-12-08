# Zero UI

The words users read in zero-ui: the apps, the Heat System's modules and devices, its modes and
states, and the words for its data. Labels use these terms in Title Case (`copy-case` in
[COPY.md](../COPY.md)); sentences use them in sentence case, except where an entry says otherwise.
What a term means in the control domain is in
[zero-thrs-control/GLOSSARY.md](../zero-thrs-control/GLOSSARY.md), linked rather than repeated.

When sources name one thing differently, the higher one wins: a *Decided* name, then the
zero-thrs-control glossary for modes and states, then MQTT topic naming for a device's Type
(see *Device names*), then the yard documents, then this glossary. The order and how to extend this file are in the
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
One part of the Heat System with its own mimic, such as Domestic Hot Water or PCM.
_Source_: zero-thrs-control glossary
_Avoid_: Circuit (for a module), Subsystem

**Domestic Hot Water**:
The module that fills and heats the hot water tanks. DHW on labels where space is short.
_Source_: zero-thrs-control glossary (module `dhw`)
_Avoid_: Fresh Water System (a different system, below)

**PCM**:
The module that stores heat in phase change material and gives it back.
_Decided_: PCM is the module's name; chosen by the product owner, 2026-12.
_Avoid_: Heat Storage

**PVT**:
The photovoltaic-thermal panels on the biminis, which make electricity and heat. Its parts are
PVT Main Bimini and PVT Owners Bimini.
_Source_: zero-thrs-control glossary (module `pvt`)
_Decided_: Main Bimini and Owners Bimini replace the yard's "FWD Bimini" and "AFT Bimini"
(energy recovery diagram 9450001); chosen by the product owner, 2026-12.
_Avoid_: Pvt, PVT Main (without Bimini), FWD Bimini, AFT Bimini

**Thrusters**:
The module that cools the AFT and FWD thrusters and recovers their heat.
_Source_: zero-thrs-control glossary (module `thrusters`)

**Drives and Shore Power**:
The module that cools the propulsion drives and the shorepower converters and recovers their heat.
Its part for the shorepower converters is ESIs.
_Source_: zero-thrs-control glossary (module `drives`)
_Avoid_: Drives & Shore Power

**DC Converters**:
The module that cools the DC-DC converters and the DC-AC inverters. Its parts are named by brand,
as asset boxes are: Brightloops AFT, Brightloops FWD and µGrids.
_Source_: zero-thrs-control glossary (module `dc`)

**Adsorption**:
The module around the adsorption chiller, which makes cooling from heat, and free cooling.
_Source_: zero-thrs-control glossary (module `adsorption`)

**High Temperature Loop**:
The loop that joins the PVT, Thrusters and PCM modules.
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

### Device names

Every device carries up to six names, each used in its own place:

| Name | Comes from | Shown | DC-DC converter | Propulsion drive | DC-AC inverter | Shorepower converter |
|---|---|---|---|---|---|---|
| Yard tag, AMCS tag, MQTT topic | the code | as tags | | | | |
| **Type** | the MQTT topic | as the title of its info dialog | DC-DC Converter | Propulsion Drive | DC-AC Inverter | Shorepower Converter |
| **Brand** | the supplier | in the mimic's asset boxes | Brightloop | Aradex | µGrid | ESI |
| **Instance** | the brand plus an addition | for one asset | Brightloop AFT | Aradex | µGrid AFT | ESI 1A |

A Type is written in Title Case; a Brand keeps the supplier's own spelling (`µGrid`, never `uGrid`
or `U-Grid`); an Instance adds position or number in the glossary's words (AFT, FWD, 1A).
_Source_: product owner, 2026-12 (naming example)

### Devices

**DC-DC Converter**:
Type of a converter from one DC voltage to another. Brand Brightloop; instances such as
Brightloop AFT.
_Source_: MQTT topic naming (`dc-dc-converter`)
_Avoid_: DC/DC Converter

**DC-AC Inverter**:
Type of the two inverters between the DC and AC grids, AFT (05-11-u101) and FWD (05-12-u101).
Brand µGrid; instances µGrid AFT and µGrid FWD.
_Source_: MQTT topic naming (`inverter`); product owner, 2026-12
_Avoid_: DC/AC Converter, DC/AC Inverter, Inverter (on its own as a type)

**Shorepower Converter**:
Type of a converter that takes shore power on board. Brand ESI; instances such as ESI 1A.
_Source_: product owner, 2026-12 (naming example); MQTT topic naming (`shore-converter`)
_Avoid_: Shore Converter, Shore Power Converter

**Propulsion Drive**:
Type of the drives that power the propulsion. Brand Aradex.
_Source_: product owner, 2026-12 (naming example)

The names below are the mimic legend's, in Title Case. The legend's name wins over the yard
documents, which call several of these devices otherwise (listed under _Avoid_).

**Switch Valve** and **3-Way Switch Valve**:
Two kinds of valve: a switch valve opens or closes (Open, Transient, Closed); a 3-way switch valve
sends the flow one way or the other (A–AB, B–AB).
_Decided_: the legend's names; chosen by the product owner, 2026-12.
_Avoid_: 2 Way Valve, 3 Way Valve (yard documents)

**3-Way Mix Valve**:
A valve that mixes two flows to a set ratio. Every mix valve on board is 3-way.
_Decided_: the legend's name; chosen by the product owner, 2026-12.
_Avoid_: Mix Valve (on its own), Mixing Valve (yard documents)

**Flow Control Valve**:
A valve whose position sets a flow.
_Source_: mimic legend
_Avoid_: Flow-Control Valve

**Manual Switch Valve**, **Manual 3-Way Valve**, **Manual Flow Valve**, **Manual Flow Control Valve**, **Manual Pump**:
Hand-operated devices. "Manual" in a device's name always means hand-operated, never the Manual
Automation Mode.
_Source_: mimic legend
_Avoid_: Ball Valve (yard documents)

**Check Valve**:
A valve that lets the flow pass one way only.
_Decided_: the legend's name; chosen by the product owner, 2026-12.
_Avoid_: Non Return Valve (yard documents), Checkvalve

**Expansion Tank** and **Expansion Valve**:
Support components that keep a circuit's pressure.
_Decided_: the legend's names; chosen by the product owner, 2026-12.
_Avoid_: Expansion Vessel (yard documents)

**Heat Exchanger** and **Pipe Heat Exchanger**:
Devices that pass heat from one circuit to another without mixing them.
_Source_: mimic legend
_Avoid_: HEX, Exchanger

**Heatpump**:
_Decided_: one word, as the yard's part list writes it; chosen by the product owner, 2026-12.
_Avoid_: Heat Pump

**Boiler Tank** and **Tank**:
Boiler Tank is the Type, as the legend names the asset; each one is an Instance named Tank 1
(AFT), Tank 2 (MID) or Tank 3 (FWD).
_Source_: mimic legend; product owner, 2026-12
_Avoid_: Boiler (on its own), Hotwater Tank, Buffer Tank (yard documents)

**Asset Types** in the legend:
Adsorption Chiller, DC Converters, HVAC, PCM Heat Battery, Propulsion Cooler, Propulsion Drive,
PVT, Shore Power Converter, Thruster. The legend writes them as "Asset - <Type>".
_Source_: mimic legend

**Pump**, **Air Trap Vessel**, **Pyranometer**, **Pressure Gauge**:
_Source_: mimic legend

**Temperature Sensor**, **Flow Sensor**, **Pressure Sensor**, **Level Sensor**, **Level Switch**:
_Source_: mimic legend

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
| AMCS | Alarm, Monitoring and Control System |
| DHW | Domestic Hot Water |
| GEA | General Engineers Alarm |
| HT / MT / LT | High / Medium / Low Temperature |
| HVAC | Heating, ventilation and air conditioning |
| PCM | Phase change material |
| PID | Proportional–integral–derivative (controller) |
| PVT | Photovoltaic-thermal |

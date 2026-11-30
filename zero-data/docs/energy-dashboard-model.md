# Energy dashboards: how the model works

This page describes how the electrical and historical energy dashboards count energy: where each number
comes from, how producers, consumers and losses are counted, why the queries are built the way they are, and
what the model can't see yet. It describes the model as built on 30 Nov 2026. Update it when the model or the
IO changes.

The research behind the query design (Flows, Range Queries, rollups, sampling, and all measurements) is in the
final version of the plan it came from:
[docs/plans/electrical-energy-dashboards.md](https://github.com/foundation-zero/zero/blob/25864462b655f43c4d2a0df15b6160bcbb3b90e3/docs/plans/electrical-energy-dashboards.md)
(ZERO-2534, ZERO-2620).

## The picture

```mermaid
flowchart LR
    shore["Shore 400 VAC"] -->|"Shore<br/>(AC, while a module runs)"| esi["Shore converters<br/>ESI 07.11, 07.12"]
    solar["Solar panels"] -->|Solar| epc["Solar converters<br/>EPC 04.31, 04.32"]
    esi -->|DC| ring
    epc --> ring
    bat["Battery packs"] <-->|"battery power<br/>(not in the graphs)"| bl["Battery converters<br/>05.41–05.46"]
    bl <--> ring

    ring(("700 VDC ring<br/>6 bus segments"))

    ring <-->|"Propulsion /<br/>Hydrogeneration"| ara["Thruster drives<br/>Aradex AFT, FWD"]
    ring --> chiller["HVAC / Chiller"]
    ring --> c350["350 VDC converters<br/>→ Domestic / Lighting"]
    ring --> c24["24 VDC supplies"]
    ring --> ugrid["Grid converters<br/>uGrid 05.11, 05.12"]
    ring --> unalloc["Segment remainders<br/>→ 700VDC unallocated,<br/>Thrusters (unallocated)"]

    c24 --> b24["24 VDC breakers<br/>→ their groups"]
    c24 --> u24["Technical /<br/>24VDC unallocated"]
    ugrid --> ac["400 VAC switchboard"]
    ac --> tags["Power tags<br/>→ their groups"]
    ac --> uac["Technical /<br/>AC unallocated"]

    esi -.-> loss["Losses"]
    ugrid -.-> loss
```

## Groups

Every series on the dashboards belongs to a **main group** and a **sub group**.

- **Producers:** Shore, Solar, Hydrogeneration.
- **Consumers:** Domestic, HVAC, Technical, Propulsion, and Losses. Losses is a consumer group, so it shows
  up in every consumer panel, the treemaps included.
- **Batteries** are neither. The production and consumption graphs leave them out, so the gap between
  production and consumption is what the batteries charge or discharge, plus the measurement error. The flow
  diagram shows them separately.

A sub group holds more than one consumer, unless that consumer is large on its own (the chiller). Load that
no signal covers goes into one *unallocated* sub group per main group.

## How each number is made

The dbt views hold one row per sample, in W, without time buckets or groups, so a query's time filter reaches
the raw tables. Each dashboard has one base query, in its production and consumption panel; the treemap reuses
its result. The base query:

1. averages each device per time bucket: an hour on the electrical energy dashboard, a day on the historical
   one, and one bucket of the last 5 minutes for the flow canvas;
2. joins the groups from the metadata tables to those averages;
3. makes the series that combine signals as sums and differences of the averages, so they don't depend on
   the bucket size;
4. turns power into energy: the average power × the part of the bucket inside the time range and before now.

Days start at 00:00 UTC: Grafana's SQL can't read the viewer's time zone, and no table holds Zero's. Whether
days should follow Zero's local time instead is still to be discussed with the team.


| Series | Main group / sub group | How it is made | Views |
|---|---|---|---|
| Shore | Shore / Shore power converter PS, SB | AC power each ESI module draws from shore, counted only while the module runs | `gld_fixed_group_power` |
| Solar | Solar / Owners bimini, Main bimini | Power each EPC converter delivers to the bus; drawing from the bus counts as 0 | `gld_fixed_group_power` |
| Thrusters | Propulsion / Thrusters, Hydrogeneration / Thrusters | Aradex power, split by sign: positive is propulsion, negative is hydrogeneration | `gld_fixed_group_power` |
| Power tags | Per tag, from `power_tag_metadata` | AC consumers with a power tag. The 10P1 and 10P2 feeders are excluded: their consumers have their own tags | `slv_power_tags` |
| AC unallocated | Technical / AC unallocated | Grid converters' AC output minus the power tag total | `slv_grid_converters`, `slv_power_tags` |
| 24 VDC breakers | Per breaker, from `dc_24v_metadata` | Breaker current × converter voltage (24 V when no supply of the converter has a valid voltage) | `slv_24vdc_currents`, `slv_24vdc_converter_voltages` |
| 24VDC unallocated | Technical / 24VDC unallocated | 24 VDC supplies' output minus the breaker total | `slv_24vdc_power_supplies` and the breakers |
| 350 VDC | Domestic / Lighting | Sum of the four 350 VDC converters on their 700 VDC side | `gld_fixed_group_power` |
| Chiller | HVAC / Chiller | Its two compressors and its seawater pump | `gld_fixed_group_power` |
| Segment remainders | Technical / 700VDC unallocated, Propulsion / Thrusters (unallocated) | Per bus segment of the 700 VDC ring (see below) | `slv_dc_ring_switches`, `slv_dc_ring_sources`, `slv_24vdc_power_supplies` |
| Shore converter losses | Losses / Shore converters | AC − DC per ESI module, while it runs | `gld_fixed_group_power` |
| Grid converter losses | Losses / Grid converters | DC input − AC output per uGrid | `slv_grid_converters` |

### The 700 VDC ring

Most 700 VDC consumers have no power signal: winches, power packs, pumps, water heaters. The ring makes them
visible per bus segment anyway. The ring has 8 DC switches (05.71–05.78) that measure current and voltage,
and 8 segments between them:

```text
05.71 | SB.01.P01 | 05.72 | SB.01.P02 | 05.73 | SB.01.P03 | 05.74 | SB.01.P04 | 05.75 | cable |
05.76 | SB.02.P01 | 05.77 | SB.02.P02 | 05.78 | cable | back to 05.71
```

For each segment and time bucket:

1. **Load** = power that flows in through its two switches − power that flows out.
2. **Measured** = the sources on the segment that have a power signal: shore and battery converters, grid
   converters, 350 VDC converters, 24 VDC supplies, thruster drives, chiller. A source that feeds the bus
   counts negative.
3. **Remainder** = load − measured: the consumers on that segment without a signal.

The remainders of SB.01.P01 and SB.01.P04 (the stern drive's segments) are *Propulsion / Thrusters
(unallocated)*. The other four are *Technical / 700VDC unallocated*. The two cable segments have nothing
connected, so their remainder is the measurement error of the switches. It stays off the dashboards.

All of this is set in metadata tables (`zero-data/dbt/macros/load_dc_ring_metadata.sql`):

- the sign of each switch, fitted from the data, because the drawings don't say which side is which;
- the segment of each source;
- the group of each segment's remainder.

Added over all segments, the switch flows cancel out. The total remainder is therefore the gap between what
the measured sources feed in and take out, whatever the switches read. The switches only decide which
segment it shows on. On 18 Nov 08:00–14:00, shore equalled consumers + losses + battery charging + cable
offset to within 0.02 kWh.

### The battery

The SoC, the energy and the number of connected packs come from the PMS (`slv_battery_totals`): the battery
totals it sends to the AFT propulsion control system. SoC is how full the connected packs are; energy is what
they hold in kWh. Disconnected packs aren't in either, so the SoC doesn't change when packs are connected or
disconnected, but the energy does. The SoC panel of the historical dashboard shows the number of connected packs
as bars: the average of each day, rounded, where hours without a connected pack count as 0.

The SoC forecast on the historical dashboard runs from a start date until 7 days after today, whatever the time
range. The start is the average of a day in the last week (UTC). For *Today* it is now, or, when no pack is
connected now, the last moment in the past day with a connected pack, so the lines don't disappear during a
disconnect.

- **SoC:** the SoC per day from the start date until today, as in the SoC panel, so a forecast can be
  compared with what happened.
- **SoC prediction:** `$daily_consumption` kWh per day taken off the energy the packs held at the start, without
  charging, shown as SoC of the same packs, until it reaches 0 %. With fewer packs connected, the same energy is
  a bigger share, so the line drops faster.
- **SoC calculated:** the straight line through the SoC of the start date and the SoC of today (the first and the
  last point of the SoC line), extended. It rises when the packs charged in between, and isn't drawn for *Today*.

The charging and discharging power on the flow diagram comes from the packs.

## Why the queries look like this

The dashboards read the raw tables through dbt views on every refresh. Nothing is stored in between.

- **No stored aggregates** (decided 25 Nov 2026, ZERO-2620). Flows, rollup tables and a scheduled
  `INSERT … SELECT` were all tested and would make long ranges fast. They aren't used because the data and
  the logic still change (new sources, metadata fixes, sign corrections), and every change would mean
  refilling the stored data. The cost: a query reads every raw row in the selected range.
- **Thin views.** The staging, silver and gold views only rename, filter and add row-level columns: no time
  buckets, no `GROUP BY` and no metadata joins. Grafana's time filter then reaches the raw time index, so a
  query reads only the files of its range. A view that groups by a calculated time (`date_bin`) makes
  Greptime read the whole table first: the old gold views took over 2 minutes, whatever the range.
- **Aggregate first, then join the metadata.** Each query averages per device and time bucket, then joins
  the groups to that small result. `power_tags` over 7 days took 15.5 s with the join first and 0.36 s with
  the join last.
- **One base query per dashboard.** The production and consumption panel holds it; the treemap reuses its
  result through Grafana's `-- Dashboard --` source. Greptime runs a CTE again for every reference, so the
  base query reads each view once and repeats a row that counts in two series (`CROSS JOIN (VALUES (1), (2))`).
- **Greptime aggregates, Grafana reshapes.** Sending raw rows to Grafana is far too slow (6 h of
  `power_tags` took 96 s), and Grafana's `$__interval` only reduces the rows returned, not the rows read.
  Sampling one value per minute and Range Queries read as many rows as an average, so they aren't used.
- **The battery comes from the PMS totals**: one row per second instead of 22 packs. The SoC panel went
  from 34 s to under 1 s for 30 days, and the SoC forecast takes 1–4 s.
- **A 300 s query timeout** on the Greptime datasources (`grafana/greptime.yaml`). The plugin's default of
  60 s is too short for 30 days on the historical dashboard.
- **Old views are dropped on deploy.** `just dbt-deploy <tier>` runs the `drop_orphan_views` macro after
  `dbt build`; it drops every view in `views` that no dbt model builds any more.

## Query times

Measured on Zero on 25 Nov 2026 (the base queries) and 30 Nov 2026 (the battery), one query at a time.

| Query | Before | 24 h | 7 d | 30 d |
|---|---|---|---|---|
| Electrical: bars and treemap (base query, hours) | > 120 s (timed out) | 4.0 s | 17.7 s | – |
| Electrical: flow canvas (last 5 minutes) | > 120 s | 1.6 s | – | – |
| Electrical: battery (last 5 minutes) | 71 s | 0.1 s | – | – |
| Historical: bars and treemap (base query, days) | > 120 s | 3.3 s | 18.1 s | 74 s |
| Historical: SoC per day | ≥ 71 s | – | – | 0.9 s |
| Historical: SoC forecast | – | 1–4 s, whatever the range | | |

The old numbers don't depend on the range: no time filter reached the raw tables. The new ones grow with it.

## Where the groups are set

| What | Where |
|---|---|
| Main group and sub group of each power tag, and which tags are excluded | `zero-data/dbt/macros/load_power_tag_metadata.sql` |
| Converter, main group and sub group of each 24 VDC breaker | `zero-data/dbt/macros/load_24vdc_metadata.sql` |
| DC switch signs, segment of each source, group of each segment | `zero-data/dbt/macros/load_dc_ring_metadata.sql` |
| Fixed groups (shore, solar, thrusters, chiller, 350 VDC, shore converter losses) | `zero-data/dbt/models/gold/gld_fixed_group_power.sql` |
| Groups of the combined series (unallocated, grid converter losses) | The dashboards' base queries |

## Caveats

### A bucket without samples counts as zero (no forward-fill)

A query averages the samples of each device within a time bucket. A device with samples in part of a bucket
counts at that average for the whole bucket; a bucket without any sample counts as 0 W. Within a bucket, the
average weighs each sample the same, not by how long its value held.

Marpower's MAS publishes on change: a tag updates only when its value changes, and MAS then publishes the
tag's topic with the latest values of all the tags in it (`zero-data/docs/CAP-MQTT-290125-070502.pdf`). A
topic goes quiet only when none of its tags changes. The power tags come from our own Modbus bridge, which
publishes at a fixed interval.

In practice every source arrives often enough for hour and day buckets (checked on Zero up to 29 Nov 2026):

- Most Marpower topics arrive every second, and the power tags every 2–6 s.
- **Aradex** is the most likely to have bigger gaps: its topics carry few tags that change while the thrusters
  are idle. A sample comes every 2 s on average. The longest gap while the PCS kept publishing was 13 minutes
  (FWD, 5 Jun 2026, during commissioning); since August it is at most 2.6 minutes, in November 56 s.
- **24 VDC breakers** come about every 17 s. Since September the longest gap of a breaker while the rest of
  Marpower kept publishing was 2 minutes. On 10 Nov 2026 19:04 – 11 Nov 13:17 UTC all 84 breakers were silent
  for 18 hours while the 24 VDC supplies kept publishing. All of them at once points to the breaker feed
  stopping, not to steady values, but the data can't tell the two apart.

Over 23–29 Nov no device had an hour without a sample (apart from the excluded 10P2 feeder), and weighing each
sample by how long it held changed the energy per source by at most 0.1 %. So the dashboards don't
forward-fill: it would make the queries slower and change nothing measurable.

The *unallocated* series take the hit when a gap does fill a bucket: when the breakers or power tags have no
data in a bucket, all of the 24 VDC or AC output counts as unallocated. That happened on 10–11 Nov.

If a source turns out to stay quiet for a whole bucket while its device keeps running (Aradex when the
thrusters hold a steady load, or the 24 VDC breakers), forward-fill it: carry its last value forward until the
next sample, up to 15 minutes, as for the *Stale data* link, so a source that has stopped doesn't keep its
last value for ever. ZERO-2748 has the research.

### Long time ranges are slow

Without stored aggregates, a query reads every raw row in its range. 30 days on the historical dashboard take
about 75 s and 60 days about 150 s; 7 days on the electrical energy dashboard about 18 s. The historical
dashboard warns in its *Range* link when the range is longer than 30 days.

### Known errors and assumptions

- **Remainders are measurements, not consumers.** A remainder holds every unmeasured consumer on its
  segment, plus the switches' measurement error (about ±1 kW per segment) and the losses of the battery and
  24 VDC converters (measured on their output side). A bucket can go below zero; it is kept as measured, so
  the energy adds up.
- **No segment remainders before 20 Oct 2026.** Before then the switch currents read about −1000 A; those
  samples are left out. A bucket counts only when all 8 switches have data in it.
- **Aradex power before 10 Nov 2026 is about 12 times too high**, so on older days with thruster use the
  remainders of SB.01.P01 and P04 go far below zero.
- **Shore converter offset only while idle:** an idle ESI module reads a DC current (07-12-tbc1a up to
  about +1.9 A, ≈ +1.2 kW) that drifts after it stops. The converter re-calibrates its current offset each
  time it starts (ESI manual MMEN09), and a module counts only while it runs, so the offset is left out.
  Checked on 24 Oct – 30 Nov 2026 (ZERO-2737): at the same load, 07-12-tbc1a's loss is 0.1–0.6 kW below
  07-11-tbc1a's, not the 1.2 kW a lasting offset would give, and less than the 0.6–1.6 kW between the two PS
  modules.
- **350 VDC consumers can't be split.** The 350 VDC output measurements (DcOpp) read 0, so the whole 350 VDC
  network is *Domestic / Lighting*, its converter losses included. The 350 VDC network is tied between aft and
  fwd, and power flows in at one converter and out at another (up to about 2 kW). Only the sum is the load.
- **Battery packs charge each other** in about 9 % of the minutes, about 15 kW. The flow diagram adds the
  charging and the discharging packs up separately, so at those times it shows both sides too high.
- **The PMS battery power isn't used (checked 26 Nov 2026).** The PMS SoC, energy and pack count match the
  packs: SoC within 1 %, energy within 1 kWh. Its net battery power reads about 0.6 kW per connected pack
  higher than the packs. On 21 Nov, with 10 packs connected all day, the energy rose 205 kWh; the packs'
  power gives 208 kWh of charging, the PMS power only 57 kWh. The PMS energy also jumps by up to 284 kWh within
  a minute while the pack count stays the same. The battery tests on board may explain both. Until this is
  checked again, no panel reads the PMS battery power; the flow diagram takes the charging and discharging power
  from the packs.
- **24 VDC supply placement is assumed.** Their load is too steady to fit to a segment. From the drawings,
  group _01 is on the aft feed and _02 on the fwd feed.
- **Solar converters aren't connected yet**, so Solar reads 0.
- **Battery converters 05.45 and 05.46 are offline.** Their segments are taken from the functional
  description.
- **Load per segment and the cable offset** aren't on the energy dashboards. They are planned for the Load
  balance dashboard (ZERO-2736).
- **Stale data:** the electrical energy dashboard shows a *Stale data* link when a source has had no sample
  for 15 minutes. It checks each raw table as a whole, so one silent device in a table with more devices
  (an ESI module, a battery pack, a grid converter) isn't flagged. The DC ring switches are the exception:
  they are checked one by one, because the ring model drops every bucket in which one of the 8 is missing.

## More IO would split the unallocated groups

These consumers have no power signal, so they end up in an unallocated group. With their own signal, each
would get a real sub group and the unallocated groups would shrink. Typical size, 16–24 Nov 2026:
700VDC unallocated about 3.3 kW, Thrusters (unallocated) about 1.2 kW, AC unallocated about 4 kW, 24VDC
unallocated about 1.8 kW.

| Consumer | Now in | Segment | What would help | Sub group with the signal |
|---|---|---|---|---|
| Compression chiller =30.11 | 700VDC unallocated while its feed is down | SB.01.P02 | Its Termodinamica feed (`termodinamica__ac_misc`) had data only Jun–early Jul and stopped on 30 Oct. Restart it | HVAC / Chiller |
| Power packs 1 and 2 =22.61, =22.62 | 700VDC unallocated | SB.01.P02, SB.02.P01 | Power from the sail-hydraulic PLC or the drives | Propulsion / Sail handling |
| Winches, feeders and furlers on DB-HDC02–06 (about 40) | 700VDC unallocated | SB.01.P02–SB.02.P02 | Power per winch drive from the sail-hydraulic PLC supplier | Propulsion / Sail handling |
| Steering power pack =15.11 | 700VDC unallocated | SB.01.P03 | Power signal | Propulsion / Steering |
| Lube oil pumps =22.11, =22.12 | Thrusters (unallocated), 700VDC unallocated | SB.01.P01, SB.02.P01 | Power signal | Propulsion / Lube oil |
| General service pumps 1–3 =34.11–34.13 | 700VDC unallocated | SB.01.P02, SB.02.P01 | Pumps 1 and backup are in the IO list (KEB1, KEB2) but have no MQTT topic. Publish them | Technical / Bilge/FiFi |
| Domestic water heaters 1–18 =25.41 | 700VDC unallocated | SB.01.P03, SB.02.P02 | Power signal; then decide between Technical / Fresh water and Domestic / Hot water | To decide |
| Anchor winches, pop-up deck winches | 700VDC unallocated | SB.02.P02 | Power signal | Technical / Deck equipment |
| Thruster drive standby | Thrusters (unallocated) | SB.01.P01, P04 | Check whether the Aradex power covers it | Propulsion / Thrusters |
| 350 VDC outputs (DcOpp U101/U102/U104) | Domestic / Lighting | – | Marpower to fix the outputs that read 0 | Lighting split per output |
| Consumers behind 10P3 (washers, dryers, dishwasher, crew sockets, toilets) | Domestic / Crew & laundry (feeder) | AC | Power tags per consumer; `power-tags/10P3/washer-1` publishes no values | Domestic / Laundry, Crew; Technical / Black water |
| AC load without a power tag | Technical / AC unallocated | AC | Find which breakers have no tag or no metadata | Per breaker |
| 24 VDC load not behind a monitored breaker (PLCs, AMCS, network, KVM) | Technical / 24VDC unallocated | 24 VDC | Current per breaker | Per breaker |

**Don't add** the THRS pumps (`marpower__thrs__pumps`) and the technical-space fans
(`marpower__350000_ventilation`): they report power, but they are most likely behind breakers that already
have a power tag, so they would be counted twice. Use them only to split a sub group, after checking in
Eplan which breakers feed them.

## Open issues

| Issue | Where it stands |
|---|---|
| Days start at 00:00 UTC | To discuss with the team: whether days should follow Zero's local time, and where that time zone would come from. Changing it means giving `date_bin` an origin in every day bucket |
| Long ranges are slow | Accepted while the model changes. When it is stable, rollups filled by a scheduled `INSERT … SELECT` from the gold views are the tested option (see the plan) |
| Sources that publish on change could leave a bucket empty | Not seen yet: the longest gaps are 13 minutes for Aradex and 2 minutes for a 24 VDC breaker, apart from outages. Forward-fill them if a source stays quiet for a whole bucket while its device runs (ZERO-2748) |
| PMS battery power and energy jumps | Check again after the battery tests; until then no panel reads the PMS battery power |
| Load per segment and the cable offset | Planned for the Load balance dashboard (ZERO-2736) |
| Consumers without a power signal | See [More IO would split the unallocated groups](#more-io-would-split-the-unallocated-groups) |

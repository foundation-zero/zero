# Thermal flows — page spec

Status: draft for Figma divergence, 2026-12-04.
Figma references: v1 `10597:181128`, v2 `12393:246500` (starting point), KPI wireframes `12744:84774`.
Divergence page: `12744:80600` in file `DDNAUHsV56fQMTh3Ej76gL`.
Figma mirror of this spec: section "Spec — Thermal flows" (`12746:109`) on that page. This file is the source of truth; update the board when it changes.

## Purpose

The heat app gets a main navigation tab **Thermal flows**, next to the **Module overview**.

| Page | Answers | Entry to |
| --- | --- | --- |
| Module overview | What state is every module and asset in? | Mimics, controls |
| Thermal flows | How well does the heat system perform as a whole: where does heat come from, where is it kept, where does it go, what is lost? | Mimics (click a module), asset info modals |

The boat's goal is to capture as much heat that would otherwise be wasted as possible, keep it on board, and spend as little electricity as possible doing so. The page makes that visible.

**Primary user:** chief engineer and ETO, studying the system in detail. **Secondary:** owners team, looking at a day or a week through the time range.

## Concepts

| Term | Meaning |
| --- | --- |
| Capture | Heat taken from assets that would otherwise be wasted: PVT, thrusters, propulsion drives, shore power converter, DC converters. |
| Generation | Heat made actively from electricity: heat pump, HVAC heat recovery, and the PCM heat batteries' electric elements. |
| Buffer | Heat kept for later: heat battery (PCM), hot water tanks (DHW). Has a capacity. |
| Conversion | Heat turned into something else: adsorption chiller (heat → cooling). |
| Consumption | Useful heat delivered: domestic hot water, fresh water heating, cooling delivered. |
| Heat loss | Heat leaving the system unused: to seawater, out through an asset (negative capture), and unmeasured. Always the last node on the output side. |

## KPIs

From the KPI wireframes (`12744:84774`). All three are shown live and over the selected period.

| KPI | Formula | Notes |
| --- | --- | --- |
| Heat system footprint | Footprint = capture + generation + loss. Shown as one gauge split into the three shares. Headline "Waste heat usage" = capture ÷ footprint. | |
| Waste heat capture | Capture ÷ (capture + heat rejected to seawater by the capture modules) | Share of the available waste heat kept on board. |
| Heat system COP | Σ heat into the system ÷ Σ electricity = the asset COPs averaged with electricity use as weight. Asset COP = heat the asset delivers ÷ electricity it uses (own pumps + its heat share of shared pumps and chiller auxiliaries). Secondary: delivered COP = heat used ÷ the same electricity. | Shown top-left. Pumps measured (`marpower__thrs__pumps.power_input`); HVAC compressor, heat pump, PCM elements, chiller auxiliaries estimated until metered. Info modal explains the calculation. |

## Page structure

1. **Header:** title, **Asset based / Module based** toggle, **Live / period** selector (Today, 24 h, 7 d, custom). In the prototype only, a data toggle (see Prototype data).
2. **KPI strip:** the three KPI widgets.
3. **Summary:** three blocks, **Heat generation** (capture + generation, kW / kWh), **Heat buffer** (charging or discharging, kW, and state of charge against capacity per buffer), **Heat consumption** (delivered + loss).
4. **Sankey:** role columns, starting from v2: Capture & generate → Buffer → Convert → Consume & loss.
5. **Drill-down:** sunburst and treemap of the selected node or the whole system, down to individual assets (PVT strings, brightloops, PCM modules, tanks).
6. **Replay:** timeline of heat in and delivered over the period with a scrubber; the Sankey and KPIs follow the scrubber.

Live = 15-minute rolling average in kW. Period = energy in kWh.

## Views

The Sankey has two views over the same data. The column layout stays the same; only the source nodes and the band colours change.

### Asset based

Source nodes are **asset groups**; the groups mostly follow the modules:

| Asset group | Assets | Role |
| --- | --- | --- |
| PVT panels | main fwd, main aft, owners (strings in drill-down) | Capture |
| Thrusters | aft, fwd | Capture |
| Propulsion drives | prop drive aft 1/2, fwd 1/2, oil coolers | Capture |
| Shore power converter | shore power | Capture |
| DC converters | brightloops aft 1–4, fwd 1–2, ugrids 1–2 | Capture |
| Heat pump | heat pump | Generation |
| HVAC | HVAC heat recovery | Generation |
| Heat battery | PCM modules 1–4 | Buffer; its electric elements are Generation |
| Hot water tanks | tanks 1–3 | Buffer |
| Adsorption chiller | chiller | Conversion |

Band colour = role (capture, generation, buffer, use, loss), using the `--flows-*` tokens. Clicking a group opens the asset info modal, reused for the group.

### Module based

Nodes are the control modules, named and coloured as in the mimics: PVT, Thrusters, Drives, DC, PCM, DHW, Adsorption, Consumers, Cooling, High temperature. Bands are the measured exchangers between modules and to seawater. Clicking a module opens its mimic.

## Data

Source: Greptime `public.marpower__thrs__heat_transfers` (W per `technical_name`, with supply and return temperature and flow), defined in `zero-thrs-control/src/thrs/control/modules/*/io.py`.

| Need | Source | State (2026-12-04) |
| --- | --- | --- |
| Heat per asset and exchanger | `marpower__thrs__heat_transfers` | Present; boat at rest and in commissioning, most values near 0. |
| Pump electrical input | `marpower__thrs__pumps.power_input` | All 18 THRS pumps, about 1.2 kW together. |
| Heat pump electrical input | `termodinamica__heat_pump` | No values; estimate. |
| PCM state of charge | `marpower__thrs__pcm_charge_controllers` | `charge` and `energy` empty; the mimic shows full / half / empty / unknown only. Estimate from temperatures. |
| PCM capacity | Docs: 4 × Flextherm Eco G2 9D, 10.5 kWh each, 58 °C | **42 kWh** total (design mock showed 600 kWh). |
| DHW tank capacity | Control code: 3 × 275 L | About 48 kWh max above 10 °C. |
| Hot water use | `marpower__250000_fresh_water__hot__hot_flow_*` + hot and cold temperatures | Present per consumer; calculate flow × ΔT. |
| Design-basis flows | Docs `9450401` load balance Sankey, `9450402` hot water Sankey, `9450001` energy recovery diagram | Basis for the estimated configurations. |

### Data rules

- **D1 Imbalance:** when in and out don't match, the gap is an **Unmeasured** node, hatched grey, on the short side. A KPI-strip chip states "Balance closes within X %". Flows are never rescaled.
- **D2 Spikes:** samples above a device's rated maximum are dropped; the device's info modal says how many.
- **D3 Exchangers measured from both sides:** one canonical side, the module that controls the exchanger. The info modal shows the other side. `pcm-heat-module1-freshwater` duplicates `pcm-freshwater-heat` and is not drawn.
- **D4 Negative capture:** drawn as a band into Heat loss, labelled "via <asset>", never as a reversed band.
- **D5 Buffer capacity:** estimated from temperatures and marked "estimated".

### Known data issues

- PCM → fresh water averages 20 kW over the week (3,335 kWh) while the PCM took in about 270 kWh. In commissioning the PCM units heat with their electric elements, so this is Generation. Until the elements are metered (candidate: power tags `erec-1/2-power-supply-heat-recovery`) it shows as Generation · estimated, the remainder as Unmeasured.
- Spikes up to 25,020 kW (thruster aft) and 10,228 kW (DC aft).
- Drive oil coolers have no heat value.

## Prototype data

Prototypes are built on real data where it exists, plus estimates, because the boat is still in commissioning and at rest. A prototype-only toggle switches between:

1. **Last 7 days**, real Greptime data with the data rules applied.
2. **Sailing**, estimated: thrusters, drives and DC converters capturing; PCM charging; DHW boosted from DC and drives.
3. **Sunny at anchor**, estimated: PVT dominant; PCM and DHW charging; adsorption cooling.
4. **Cold, cloudy, shore power**, estimated: little capture; heat pump generating; buffers discharging; lowest COP.

Estimates are based on the design-basis Sankeys and equipment ratings, and are marked "estimated" in the info modals.

## Figma divergence

Both options are Sankey-based and start from v2, at 1920×1080 in dark mode, with the Asset/Module toggle and replay.

- **A. Refined role columns:** v2 cleaned up, the KPI strip and summary added, and the drill-down in a side panel.
- **B. Balance first:** the KPI strip and the generation / buffer / consumption summary lead; the Sankey sits below; the sunburst and treemap are a full-width drill-down section.

Each option is drawn in both views (Asset, Module) and with one open drill-down.

## Iteration 2 (B, asset based)

Chosen base: option B, asset based. Changes in iteration 2:
- Heat system COP card top-left, above the footprint gauge.
- Every asset shows heat, electricity (kWe) and its own COP, in the generation card and the Sankey labels.
- COP info modal (600 px) explains the formula with a per-asset table and the weighted-average check.
- "Balance closes within X %" chip gets an info icon and hover box: what the gap is, where it comes from, and a < 5 / 5–15 / > 15 % reading scale.
- Sunburst shows the total system: top half heat in, bottom half heat out, rings in/out → role → asset or destination.
- Earlier iterations stay in Figma for tracking; each iteration is a new frame.

## Iteration 3 (Explore toggle)

The Explore section gets a flow toggle **Heat in | Heat out | In & out** (default In & out), next to the form toggle (sunburst + treemap, sunburst, treemap). It sets both charts:
- **Heat in:** full-circle sunburst, rings role → asset group → asset; treemap of sources with each asset's COP on its tile.
- **Heat out:** full-circle sunburst, rings use/stored/loss → destination → part; treemap grouped by use, stored, loss.
- **In & out:** sunburst top half in, bottom half out; two treemaps side by side on the same scale with "=" between them.
Selecting a segment or tile highlights its bands in the Sankey.

## Iteration 4 (banner + tokens)

Frame B4 is B2 with the library **Navigation** banner (Active tab = Thermal flows), and with colours and text styles bound to Foundations wherever a match exists. Card "Tokens — reused & to add" next to the frame holds the full list.

Reused: `--foreground`, `--foreground-muted`, `--background`, `--background-muted`, `--border`, `--border-subtle`, `--brand` (COP accent), `--constructive` / `--constructive-muted` (capture), `--destructive` / `--destructive-muted` (loss), `--warning`; text styles UI/XS and UI/XXS for single-line text.

To add, colour: a `--thermal` group with `generation`, `buffer`, `buffer-foreground`, `conversion`, `use`, `unmeasured`, `unmeasured-hatch`, the aliases `capture` and `loss`, and `temp-hot/warm/cold/low` for the module view. Also `--background-raised` (tiles inside cards), `--constructive-subtle` (tinted chip) and opacity tokens for bands (0.42) and tints (0.18). `--flows-*` is not reused, because in the mimics it means loop temperature and fresh water, not roles.

To add, type: Display/XL (Urbanist Bold 52), Display/L (40), Heading/Page (30), Heading/Section (22), Label/Caps (Inter Semi Bold 11, caps, 6–8 % tracking), UI/Body 13, UI/Body strong 13, UI/Value 15, UI/Caption 11, and a multi-line UI/XS with 1.5 line height.

## Iteration 5 (existing type styles only)

Frame B5 is B4 with every text on one of the five Foundations styles (UI/XXS 10, XS 12, Small 14, Medium 16, Large 20), with no overrides. Mapping: 10 → XXS; 11–13 → XS (13 bold → Small); 14–15 → Small; 16 → Medium; 20 and up → Large. Caps labels are typed in capitals. The type styles proposed in iteration 4 are dropped, to keep the library small.

Gaps flagged (card "B5 · Type gaps"):
1. **Add one style:** Heading/Display, Urbanist Bold 40. Without it the hero KPIs fall to 20 px and the COP no longer leads. Urbanist is already the header font in code (`--font-headers`).
2. **Change, don't add:** the UI styles have a line height equal to the font size, so wrapped text touches. About 1.4 × size would match zero-ui's Tailwind sizes.
3. **Accept:** caps tracking, semibold emphasis and the 11 / 13 / 15 px sizes are not needed.

## Iteration 6 (Headlines + thermalflows tokens)

Foundations (`zpvEN53WKjaCe5Otpl8gqM`) already publishes Headline 1–6 (Urbanist SemiBold), Paragraph P1/P2 and Small/S1. They were missed in iteration 5, so no new type styles are added. Frame B6:

| Role | Style |
| --- | --- |
| Hero KPI (COP) | Headline/Headline 2 (48/52) |
| Card values | Headline/Headline 3 (40/44) |
| Page title, footprint value | Headline/Headline 4 (32/36) |
| Section titles, tank values, Explore centre | Headline/Headline 5 (24/28) |
| Wrapped text (tooltip, notes) | Small/S1 (12/20) |
| Everything else | UI/XXS, XS, Small, Medium, Large |

New Semantic colour group `--thermalflows` (Light, Dark, Truedark; web code syntax `var(--thermalflows-*)`):

| Token | Light | Dark |
| --- | --- | --- |
| `--capture` | → `--general/--constructive-muted` | same |
| `--generation` | #C26A12 | #E08A2E |
| `--buffer` | #6E52C2 | #8B6FD6 |
| `--buffer-foreground` (text) | #5B3FB0 | #C9B8FF |
| `--conversion` | #12857D | #22A39A |
| `--use` | #1E86C2 | #3FA7E0 |
| `--loss` | → `--general/--destructive-muted` | same |
| `--unmeasured` | → `neutral-grey/500` | same |
| `--unmeasured-hatch` | → `neutral-grey/300` | same |

The module view's temperature colours use the existing `--thermal/--heating-*` and `--thermal/--cooling-*` tokens.

## Iteration 7 (library components)

Frame B7 swaps every custom control that has a library match. Card "B7 · Component gaps" next to it has the full list.

Reused: Navigation; Tabs - Pill (view toggle, time range, Explore form); button - secondary with `ri-arrow-down-s-line` (data source, replay period); badge/Secondary (balance chip); badge/Constructive (waste heat capture); tooltip (Upward; its max width 200 is lifted to 400 by override); Remix icons `ri-information-line` and `ri-arrow-right-line`, replacing the local Icon / Info.

Missing, most used first: Card, Segmented control (the Tabs - Pill groups have no container), Legend item, Stat / KPI value, Meter bar, Table row, rich Tooltip (title + body + scale), semicircle Gauge (Gauge 360 is a full single-value circle), Fill level (Boilers is a mimic card), Timeline scrubber. The Sankey, sunburst and treemap stay page-specific local components.

## Iteration 8 (joined button toggles)

Frame B8: every toggle is a joined group of **button - secondary** instances, the pattern of the "Numeric / gauges toggle" (`12744:138657`). The active option is State :Active and the others :Idle, with outer corners 8 and a shared border (Idle strokes 1/1/1/0). This replaces the Tabs - Pill of B7. The Explore header gets back the iteration 3 flow toggle **Heat in | Heat out | In & out** (In & out active), next to the form toggle. The Segmented control gap from B7 still stands: the pattern lives only as a local component in the app-screens file.

## Configurations

Section `12744:138849` shows the B8 design (`12744:138850`, untouched) above four configurations side by side, each a copy of B8 with its own data:

1. **Last 7 days (real data):** 7-day averages from Greptime with D1–D5 applied. The PCM electric elements (19.9 kW, estimated 20.3 kWe) feed the heat battery, which heats fresh water; thrusters, PVT and drives lose 1.0 kW (D4). System COP 1.0, waste heat usage 5.4 %.
2. **Sailing (estimated):** drives, PVT, thrusters and DC capture 28 kW; buffers charge 8 kW; adsorption cools 3.6 kW. System COP 12.4, delivered 5.8.
3. **Sunny at anchor (estimated):** the B8 data as is.
4. **Cold, cloudy, shore power (estimated):** heat pump and PCM elements generate 12 kW; buffers discharge 4 kW. System COP 2.3.

Every configuration balances to 0.0 kW. Finding: in the real data many sources are below 1 kW, so their left-column labels stack. The prototype groups sources under 1 kW (or 3 % of heat in) into one expandable "Other" node.

## Decided after review

- **O1:** footprint headline = capture ÷ footprint.
- **O2:** the PCM heat batteries are buffers that can also generate with their electric elements; in commissioning they do. The Sankey draws the element as a Generation source feeding the heat battery.
- **O3:** sunburst, treemap or both for the drill-down is explored in the Figma divergence.

## Prototype

Route `/thrs/thermal-flows`, first main tab. Code in `components/thermal-flows/`; every KPI, the Sankey, the sunburst and the treemap derive from one flow model per configuration (`SCENARIOS`), with the data toggle in the header. KPIs are recomputed from the flows, so some differ slightly from the Figma numbers (sailing waste heat capture 83.9 % instead of 86.2 %). Sources below 3 % of heat in fold into one "Other" node per role. Not yet wired to Greptime: the history resolvers in `thrs-api` live on `feature/thrs-monitoring`. Time range and replay are visual only.

## Prototype at B11

The prototype matches Figma frame B11 (12796:2311). These are the code pieces behind each part of the design:

- **Sub header**: sticky under the navigation, with a shadow once the page scrolls under it. The view toggle is on the left; the time range and data source are on the right. The page has no title.
- **Hero**: five equal cards (`BalanceHero`). The waste heat card shows Share and Recovered as half-circle gauges (`HeroGauge`). The water tanks show a water level bar next to the heat bar (`BufferState.waterLevel`). Formulas and caveats sit in info hovers (`InfoHint`).
- **Heat flows card**:
  - Bands are SVG linear gradients from the source role colour to the target role colour (stops at 8 % and 92 %).
  - The legend includes Stored.
  - The balance chip has no outline.
  - In the asset view, clicking a node opens `NodeDetails`, the grouped asset modal: heat, electrical input, COP, flows in and out, and a link to the mimic.
- **Tooltips**: chart hovers use the design-system tooltip (`ChartTooltip`), not the SVG `<title>`.
- **Timeline** (`FlowTimeline`): follows the time range picked in the sub header (`timelineWindow`). Live and Today show a cursor at now; in Today the cursor can be dragged back to earlier today. 24 h and 7 d average over the whole range and show no cursor. The scenarios are a moment at 13:00 (`NOW_HOUR`).

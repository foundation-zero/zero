---
name: Zero UI
description: Monitoring and control apps for S/Y Zero's technical systems (heat, loads, domestic, power), on board and ashore.
colors:
  # Keys are zero-ui's semantic token names (Tailwind: bg-<key>, text-<key>, border-<key>).
  # Values are Foundations › Semantic › Light. Dark values are in the Colors section.
  background: "#fafafa"
  foreground: "#121619"
  muted: "#dbe2e7"
  muted-foreground: "#32393f"
  dull: "#c4cbd0"
  disabled: "#949fa7"
  disabled-foreground: "#68747f"
  inverse: "#32393f"
  inverse-foreground: "#f4f9fe"
  inverse-muted: "#121619"
  inverse-muted-foreground: "#c4cbd0"
  border: "#acb4bc"
  border-subtle: "#c4cbd0"
  inverse-border-subtle: "#434c54"
  brand: "#446a88"
  brand-muted: "#5685a9"
  brand-dull: "#779dbb"
  attention: "#7e9702"
  constructive: "#7e9702"
  warning: "#ffaa00"
  destructive: "#f01900"
  heating-low: "#eec4a0"
  heating-medium: "#cc5828"
  heating-high: "#8c1400"
  cooling-low: "#a0bdd0"
  cooling-medium: "#4a7a9b"
  cooling-high: "#254460"
typography:
  headline-1: { fontFamily: Urbanist, fontSize: 56px, fontWeight: 600, lineHeight: 64px }
  headline-2: { fontFamily: Urbanist, fontSize: 48px, fontWeight: 600, lineHeight: 52px }
  headline-3: { fontFamily: Urbanist, fontSize: 40px, fontWeight: 600, lineHeight: 44px }
  headline-4: { fontFamily: Urbanist, fontSize: 32px, fontWeight: 600, lineHeight: 36px }
  headline-5: { fontFamily: Urbanist, fontSize: 24px, fontWeight: 600, lineHeight: 28px }
  headline-6: { fontFamily: Urbanist, fontSize: 20px, fontWeight: 600, lineHeight: 24px }
  subhead-1: { fontFamily: Urbanist, fontSize: 20px, fontWeight: 700, lineHeight: 24px, letterSpacing: 0.1em }
  subhead-2: { fontFamily: Urbanist, fontSize: 16px, fontWeight: 700, lineHeight: 24px, letterSpacing: 0.1em }
  paragraph-1: { fontFamily: Inter, fontSize: 20px, fontWeight: 400, lineHeight: 36px }
  paragraph-2: { fontFamily: Inter, fontSize: 16px, fontWeight: 400, lineHeight: 32px }
  ui-large: { fontFamily: Inter, fontSize: 20px, fontWeight: 500, lineHeight: 20px }
  ui-medium: { fontFamily: Inter, fontSize: 16px, fontWeight: 500, lineHeight: 16px }
  ui-small: { fontFamily: Inter, fontSize: 14px, fontWeight: 500, lineHeight: 14px }
  ui-xs: { fontFamily: Inter, fontSize: 12px, fontWeight: 400, lineHeight: 12px }
  ui-xxs: { fontFamily: Inter, fontSize: 10px, fontWeight: 400, lineHeight: 10px }
  small-1: { fontFamily: Inter, fontSize: 12px, fontWeight: 400, lineHeight: 20px }
rounded:
  xs: 4px
  sm: 6px
  md: 8px
  lg: 10px
  xl: 14px
  full: 9999px
spacing:
  unit: 4px
components:
  button-primary: { backgroundColor: "{colors.inverse}", textColor: "{colors.inverse-foreground}", typography: "{typography.ui-medium}", rounded: "{rounded.md}", padding: 8px 12px, height: 36px }
  button-primary-hover: { backgroundColor: "{colors.inverse-muted}" }
  button-primary-active: { backgroundColor: "{colors.brand}" }
  button-secondary: { backgroundColor: "{colors.muted}", textColor: "{colors.muted-foreground}", typography: "{typography.ui-medium}", rounded: "{rounded.md}", padding: 8px 12px, height: 36px }
  button-secondary-hover: { backgroundColor: "{colors.dull}", textColor: "{colors.foreground}" }
  button-ghost: { textColor: "{colors.muted-foreground}", typography: "{typography.ui-medium}", rounded: "{rounded.md}", padding: 8px 12px, height: 36px }
  button-ghost-hover: { backgroundColor: "{colors.dull}", textColor: "{colors.foreground}" }
  badge-default: { backgroundColor: "{colors.inverse}", textColor: "{colors.inverse-foreground}", typography: "{typography.ui-small}", rounded: "{rounded.md}", padding: 4px 8px, height: 20px }
  card: { backgroundColor: "{colors.background}", rounded: "{rounded.xs}", padding: 20px 24px }
  alert: { backgroundColor: "{colors.dull}", rounded: "{rounded.sm}", padding: 16px }
  tooltip: { backgroundColor: "{colors.border-subtle}", textColor: "{colors.foreground}", typography: "{typography.paragraph-2}", rounded: "{rounded.md}", padding: 4px 12px }
---

# Design System: Zero UI

## Overview

Zero UI is the web front end for S/Y Zero's technical systems: the heat app, loads, domestic,
power tags and the simulators. People use it to see whether the yacht's systems are healthy and to
change them safely. It is a working tool, not a showcase: dense, calm, legible on a 24" touch panel
in an engine room and on a cabin iPad, in light and in dark. See [PRODUCT.md](PRODUCT.md) for who
uses it and where.

**Source of truth.** The Figma libraries decide what the design is:
[Foundations](https://www.figma.com/design/zpvEN53WKjaCe5Otpl8gqM/Foundations) for colours, type,
spacing and icons, and [Web app Library](https://www.figma.com/design/sJJva5wHcwY62tIBG4Jsd8/Web-app-Library)
for components. The file *App screens - On board monitoring* shows finished screens as examples; it
does not define tokens or components. This file translates the libraries into the names you type in
code. Where the code does not yet match Figma, [zero-ui/GAPS.md](zero-ui/GAPS.md) lists the known
differences.

**How to use this file (agents).**

1. These rules are prescriptive. Follow them unless the person you work for explicitly asks you to
   break one. Then do it, and name the rule you broke in your reply and in the PR description.
   Never edit DESIGN.md to make an exception legal; changing a rule is a separate, reviewed change.
2. When Figma and the code disagree, use the closest existing token or component, never a raw
   value, and add an entry to `zero-ui/GAPS.md`.
3. Stop and ask before you create a new token, component or variant. Agents do not grow the
   design system on their own.
4. Detail lives in the VitePress docs in `zero-ui/docs/` (`pnpm docs:dev`): colours, typography,
   components, mimic symbols. This file holds the rules; the docs hold the catalogue.

**Key characteristics:**

- Neutral greys carry the interface; colour is reserved for brand, state and the physics (heat,
  cold, flow, energy).
- Flat surfaces separated by tone and thin borders, not shadows.
- Two type families: Urbanist for headings, Inter for everything else.
- Light, dark and every state are designed, not derived.

## Colors

A cool neutral-grey interface with one steel-blue brand colour, four state colours and dedicated
ramps for heating, cooling, flows and energy.

Use the **semantic** tokens below in components and screens. The primitive ramps (`neutral-grey-*`,
`brand-a-*`, `accent-a-*` … `accent-f-*`) exist only to build semantic tokens; do not use them in
screens.

### Surfaces and text

| Token (`bg-`/`text-`/`border-`) | Light | Dark | Use for |
| --- | --- | --- | --- |
| `background` / `foreground` | #fafafa / #121619 | #22272b / #f4f9fe | Page and body text |
| `muted` / `muted-foreground` | #dbe2e7 / #32393f | #121619 / #c4cbd0 | Recessed areas, secondary text |
| `dull` | #c4cbd0 | #32393f | Hover fills on neutral controls |
| `disabled` / `disabled-foreground` | #949fa7 / #68747f | #434c54 / #68747f | Disabled controls only |
| `inverse` / `inverse-foreground` | #32393f / #f4f9fe | #f4f9fe / #121619 | Primary buttons, default badges |
| `inverse-muted` / `inverse-muted-foreground` | #121619 / #c4cbd0 | #dbe2e7 / #32393f | Hover on inverse, popovers |
| `border` / `border-subtle` | #acb4bc / #c4cbd0 | #546069 / #434c54 | Dividers, card and input borders |

Dark mode is the `.dark` class (`@custom-variant dark`), set by `DarkModeToggle`. The dark values
above are Foundations' **Truedark** mode. Ignore Foundations' warmer *Dark* mode; it is not used.

### Brand and state

| Token | Light | Dark | Means |
| --- | --- | --- | --- |
| `brand` (`-muted`, `-dull`) | #446a88 | #99b6cc | Selection, active, primary emphasis |
| `constructive` (`-muted`, `-dull`) | #7e9702 | #d2fc03 | OK, running, on target |
| `attention` (`-muted`, `-dull`) | #7e9702 | #d2fc03 | Needs a look, not a fault |
| `warning` (`-muted`, `-dull`) | #ffaa00 | #ffaa00 | Out of range, degraded |
| `destructive` (`-muted`, `-dull`) | #f01900 | #f01900 | Fault, alarm, irreversible action |

`-muted` and `-dull` are the same hue at lower emphasis: use `-dull` for large tinted fills (alert
backgrounds) and `-muted` for borders and secondary marks on that fill.

### Physics colours

| Token family | Means |
| --- | --- |
| `heating-low/medium/high` | Heat, by intensity |
| `cooling-low/medium/high` | Cold, by intensity |
| `port` | The port side of the boat; starboard is `constructive` |
| `flows-fill-*`, `flows-heat-*`, `flows-use-*`, `flows-pipe*`, `flows-connecting` | Flows in mimics and Sankey-style diagrams |
| `energy-generation-*`, `energy-consumption-*`, `energy-netto-*` | Energy balance charts |

### Named rules

**The Semantic-Only Rule.** Screens and components use semantic tokens (`bg-muted`,
`text-destructive`). Never a hex, `rgb()`, `oklch()`, an arbitrary class (`bg-[#…]`), a primitive
(`bg-neutral-grey-300`) or a Tailwind palette colour (`text-red-500`, `bg-white`). Exceptions: mimic
SVGs that bind colour through `useStateColor`, and `src/assets/index.css` itself.

**The Physics Rule.** Heating red and cooling blue mean heat and cold, and nothing else. Never use
them for brand, warnings or decoration. State colours (`warning`, `destructive`) never stand in for
heat.

**The Never-Colour-Alone Rule.** A state is never carried by colour only: pair it with an icon, a
label or a pattern. This matters doubly on board, where panels sit in bright engine rooms.

**The Both-Modes Rule.** Every screen and component is checked in light and dark. A colour that works
in one mode is not assumed to work in the other.

## Typography

**Headings:** Urbanist (`font-headers`; `h1`–`h6` and `header` get it by default).
**Everything else:** Inter (`font-ui`, the default).

Use the Foundations text styles. Each maps to a class string:

| Figma text style | Classes |
| --- | --- |
| Headline 1 (56/64, semibold) | `font-headers text-6xl font-semibold` |
| Headline 2 (48/52) | `font-headers text-5xl leading-13 font-semibold` |
| Headline 3 (40/44) | `font-headers text-4xl leading-11 font-semibold` (GAPS: no 40px size) |
| Headline 4 (32/36) | `font-headers text-3xl leading-9 font-semibold` (GAPS: no 32px size) |
| Headline 5 (24/28) | `font-headers text-2xl leading-7 font-semibold` |
| Headline 6 (20/24) | `font-headers text-xl leading-6 font-semibold` |
| Subhead 1 (20/24, bold, +10%) | `font-headers text-xl leading-6 font-bold tracking-widest` |
| Subhead 2 (16/24, bold, +10%) | `font-headers text-base leading-6 font-bold tracking-widest` |
| P1 Default / Bold (20/36) | `text-xl leading-9` / `+ font-semibold` |
| P2 Default / Bold (16/32) | `text-base leading-8` / `+ font-semibold` |
| UI Large / Medium / Small (20, 16, 14; medium) | `text-xl` / `text-base` / `text-sm` `font-medium leading-none` |
| UI XS / XXS (12, 10; regular) | `text-xs` / `text-2xs` `leading-none` |
| S1 Default / Bold (12/20) | `text-xs leading-5` / `+ font-semibold` |

Use the `UI` styles for labels in controls, the `Paragraph` styles for running text, `Small` for
captions and helper text. The em-relative sizes (`text-rsm`, `text-rxl` …) are for SVG mimics that
scale with their container; do not use them in normal layout. Sizes below `text-2xs` are mimic-only.

## Layout

- **Spacing** is the Foundations 4px scale, which is Tailwind's default spacing scale
  (`p-1` = 4px, `gap-3` = 12px, `p-6` = 24px). Use scale steps only; never `p-[13px]`.
- **Breakpoints:** Tailwind's defaults plus `desktop` (90rem / 1440px), `3xl` (120rem) and `4xl`
  (144rem). The main targets are 1920×1080 panels and desks and iPads in both orientations.
- **Grids:** `grid-cols-1` … `grid-cols-14` and up to 42 in steps of 3 are generated for every
  breakpoint; use them instead of arbitrary grid templates.
- **Density:** information-dense but not cramped. A screen that needs to scroll on a 1920×1080 panel
  to show a module's state is a layout problem, not a content one.
- **Page structure:** `TopNavigation` and the app's navigation component on top, content below.
  Do not build a new navigation pattern per module.

## Elevation & Depth

Flat by default. Depth comes from tone (`background` → `muted` → `dull`) and 1px `border` /
`border-subtle` lines. Foundations has no effect styles; the code uses only `shadow-xs` on buttons
and `shadow-md` on popovers.

**The Flat Rule.** Do not add shadows, glows or gradients to new components. Floating layers
(popover, dialog, drawer, tooltip) come from their `components/ui` components with the elevation
they already have.

## Shapes

Radii are a fixed scale; use the class, never an arbitrary radius.

| Class | Value | Used by |
| --- | --- | --- |
| `rounded-xs` | 4px | Cards, checkboxes |
| `rounded-sm` | 6px | Alerts |
| `rounded-md` | 8px | Buttons, inputs, selects, tooltips, small badges |
| `rounded-lg` / `rounded-xl` | 10px / 14px | Larger badges, dialogs |
| `rounded-full` | — | Pills, number badges, status dots |

Borders are 1px. Icons come from `@remixicon/vue` (`RiAddLine`), or from
`@common/components/icons` when Remix has no match; never another icon set, never inline SVG copied
from elsewhere.

## Components

Use what exists before building anything. Look in this order:

1. `zero-ui/src/components/ui/` (shadcn-vue on reka-ui): badge, breadcrumb, button, card, checkbox,
   dialog, drawer, empty, hover-card, input, input-group, label, number-field, popover, scroll-area,
   select, slider, switch, table, tabs, textarea, toggle, toggle-group, tooltip.
2. `zero-ui/src/modules/common/components/`: app-launcher, bottom-tabs, collapsible, dark-mode,
   info-tooltip, labeled-input, list, nav-list, navigation, progress-bar, responsive-dialog,
   status-pill, step-slider, tab-links, temperature-display, time-based-chart and others.
3. `zero-ui/src/modules/thrapp/mimics/` for mimic symbols (pumps, valves, sensors, exchangers).

If none fits, stop and ask; do not create a new component, or a new variant of an existing one,
without being asked.

### Buttons

`<Button>` from `@/components/ui/button`. Never a styled `<button>` or `<div @click>`.

| Figma | Code | Use |
| --- | --- | --- |
| button - primary | `variant="default"` | The one main action in a view |
| button - secondary | `variant="secondary"` | Other actions |
| button - ghost | `variant="ghost"` | Actions in toolbars, rows, dense UI |
| button - tertiary | none yet (GAPS) | Text-only action; until it exists use `ghost` |
| primary, Destructive=True | none yet (GAPS) | Irreversible actions; until it exists ask |

36px high, `rounded-md`, 8px gap between icon and label. Icon-only buttons use `size="icon"` and
always have an `aria-label` and a tooltip.

### Badges and status

`<Badge>` with `default`, `secondary`, `brand`, `constructive`, `warning` or `destructive`. Module
modes (Idle, Boosting, Recovery …) use the module-mode badges from Web app Library › Badge, mapped
through `status-pill`; do not invent a colour per mode.

### Cards / containers

`bg-background`, `border border-border-subtle`, `rounded-xs`, padding `px-6 py-5`. Cards sit on
`muted` areas or on the page directly; never nest a card in a card.

### Inputs and selects

`input`, `number-field`, `select`, `labeled-input`. Every input has a visible label; helper and
error text sit below it in the `Small` style. Errors use `destructive` and a message, never only a
red border.

### Navigation

Main tabs: bottom-border tabs (active = `attention` underline). Secondary choices: pill tabs
(`rounded-full`, active = `brand-dull`). Use `tab-links` / `tabs`; do not build tabs by hand.

### Alerts

The Alerts set: `default`, `constructive`, `warning`, `destructive`, as a `-dull` fill with a `-muted`
border and an icon. There is no code component yet (GAPS); ask before building one.

### Data values (signature)

Every number an operator reads follows these rules:

- **Units always.** Every value carries its unit, with a space: `62.5 °C`, `14 L/min`, `3.2 kW`,
  `45 %`, `2.1 bar`. The same quantity uses the same unit and the same number of decimals
  everywhere in the app.
- **Stale is visible.** A missing, stale or offline value looks different from a live one (for
  example `text-disabled-foreground` plus an icon) and says since when. Never show `0.0`, a dash or
  a frozen number that reads as live.
- **Setpoint vs actual.** A setpoint and an actual value are labelled apart and styled apart; they
  can never be mistaken for each other.
- **Signs agree.** ΔT, heat and flow signs and arrow directions agree with each other and with the
  mimic's flow direction.
- **Mode is unmistakable.** Automatic vs manual control, and the AMCS mode, are visible on every
  screen of a module, also after scrolling and on an iPad.
- **Changes are deliberate.** A change to the plant shows what will be sent, that it was sent, and
  whether the plant took it or refused it. An input never sends while the user is typing.
- **Tags match.** Labels agree with the yard tags and pos tags shown beside them.

### Charts

ECharts through `vue-echarts` is the preferred library; reuse `time-based-chart` for time series.
Another library is fine when ECharts cannot do the job; say why in the PR. Series colours come from
the physics and state tokens above (heat red, cooling blue, energy ramps), never from ECharts'
default palette. One y-axis per chart. Tables use `@tanstack/vue-table` with `components/ui/table`.

### Mimics

Mimic symbols are SVG components built from Web app Library › Mimics. Follow
`zero-ui/.github/instructions/figma-component-authoring.instructions.md` and
`mimic-module-layer-authoring.instructions.md`; colours come from the physics tokens through
`useStateColor`.

## Do's and Don'ts

### Do:

- **Do** use a semantic token for every colour, and a scale step for every size, space and radius.
- **Do** reuse a component from `components/ui` or `modules/common/components` before writing markup.
- **Do** check every screen in light and dark.
- **Do** give every value its unit and make stale data look stale.
- **Do** pair every state colour with an icon or a label.
- **Do** log every Figma ↔ code difference you work around in `zero-ui/GAPS.md`.
- **Do** say in your reply and PR which rule you broke, when you were asked to break one.

### Don't:

- **Don't** write hex, `rgb()`, `oklch()`, arbitrary values (`bg-[#…]`, `p-[13px]`) or Tailwind
  palette colours in `.vue` or `.ts` files (mimics and `index.css` excepted).
- **Don't** use primitives (`bg-brand-a-600`, `text-neutral-grey-800`) in screens.
- **Don't** use heating red or cooling blue for anything but heat and cold.
- **Don't** add shadows, gradients or glows.
- **Don't** create tokens, components or variants without being asked.
- **Don't** use an icon set other than Remix icons.
- **Don't** show "THRS" to users; it is "Heat" or "heat app" (route paths like `/thrs` are fine).
- **Don't** edit DESIGN.md to allow an exception.

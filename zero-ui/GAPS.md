# Figma ↔ code gaps

Where zero-ui's code differs from the Figma libraries. **Figma is the source of truth**:
[Foundations](https://www.figma.com/design/zpvEN53WKjaCe5Otpl8gqM/Foundations) for tokens,
[Web app Library](https://www.figma.com/design/sJJva5wHcwY62tIBG4Jsd8/Web-app-Library) for
components. See [DESIGN.md](../DESIGN.md) for the rules.

**Agents:** when you work around a difference (DESIGN.md: "use the closest existing token and log
it"), add an entry at the bottom of the list. Don't edit or close other entries; a person closes an
entry when Figma and code match again. The sprint-end design system audit reads this file.

## How Figma names map to code

### Primitives

The values are identical; only the names differ.

| Foundations › Primitives | CSS custom property | Tailwind |
| --- | --- | --- |
| `neutral/500` | `--color-neutral-500` | `bg-neutral-500` |
| `neutral-grey/500` | `--color-neutral-grey-500` | `bg-neutral-grey-500` |
| `brand/A/500` | `--color-brand-a-500` | `bg-brand-a-500` |
| `accent/A/500`, `accent/B/…`, `accent/C/…` | `--color-accent-a-500` … `-c-` | `bg-accent-a-500` |
| `accent/D - True red/500` | `--color-accent-d-500` | `bg-accent-d-500` |
| `Thermal/Heating/500` | `--color-accent-e-500` | `bg-accent-e-500` |
| `Thermal/Cooling/500` | `--color-accent-f-500` | `bg-accent-f-500` |

### Semantic tokens

Foundations › Semantic, group `--general/`, mode Light = `:root`, mode Truedark = `.dark`.

| Foundations › Semantic | Code token (Tailwind suffix) |
| --- | --- |
| `--background`, `--foreground` | `background`, `foreground` |
| `--background-muted`, `--foreground-muted` | `muted`, `muted-foreground` |
| `--background-dull` | `dull` |
| `--background-disabled`, `--foreground-disabled` | `disabled`, `disabled-foreground` |
| `--background-inverse`, `--foreground-inverse` | `inverse`, `inverse-foreground` |
| `--background-inverse-muted`, `--foreground-inverse-muted` | `inverse-muted`, `inverse-muted-foreground` |
| `--border`, `--border-subtle`, `--border-subtle-inverse` | `border`, `border-subtle`, `inverse-border-subtle` |
| `--brand`, `--attention`, `--constructive`, `--warning`, `--destructive` (+ `-muted`, `-dull`) | same names |
| `--thermal/--heating-*`, `--thermal/--cooling-*` | `heating-*`, `cooling-*` |
| `--Flows/--flows-*` | `flows-*` |
| `--Energy/--Energy-*` | `energy-*` |

Text styles map to class strings; see the Typography table in DESIGN.md. Components are named after
the Vue component and their variant properties after its props.

## Gaps

Each entry: what Figma says, what the code does, what agents do meanwhile.

### G-01 Two dark modes in Figma, one in code
- **Figma:** Semantic has *Dark* (warm `neutral/*` greys) and *Truedark* (cool `neutral-grey/*`).
- **Code:** `.dark` matches *Truedark* exactly. *Dark* has no code equivalent.
- **Decided (2026-12-03):** Truedark is the dark mode; ignore Figma's *Dark* mode. Open until *Dark*
  is removed from Foundations.
- Logged: 2026-12-03, baseline.

### G-02 Semantic token names differ
- **Figma:** `--foreground-muted`, `--background-disabled`, `--border-subtle-inverse` …
- **Code:** `muted-foreground`, `disabled`, `inverse-border-subtle` … (table above).
- **Meanwhile:** use the code names. Fix: rename one side, and set each Figma variable's WEB code
  syntax to the code name.
- Logged: 2026-12-03, baseline.

### G-03 Energy colours: code light uses Figma's dark values
- **Figma:** Light and Dark differ, e.g. `energy-netto-medium` #006a60 (light) / #007a6e (dark),
  `energy-consumption-low` #3a1a3a / #5a2e5a.
- **Code:** `:root` has the Dark values; `.dark` has no energy overrides.
- **Meanwhile:** use the tokens; the values are fixed in `index.css`.
- Logged: 2026-12-03, baseline.

### G-04 Tokens only in code
- `primary`, `secondary`, `card`, `accent`, `ring`, `chart-1…5`, `sidebar-*` (shadcn defaults in
  `oklch`, not from Foundations), plus `input-*`, `button-foreground`, `popover` (aliases).
- **Meanwhile:** don't use the shadcn defaults in new code; use the Foundations-backed tokens.
  `components/ui/tooltip` still uses `bg-primary` (see G-09).
- Logged: 2026-12-03, baseline.

### G-05 Tokens only in Figma
- `--strings/--string-1…6` (PV string colours), `--foreground-5%`, `--background-50%`,
  `--transparent`, and paint styles (Cooling–Heating gradient, Heat/Cool only scale, Warning and
  Error overlay, Electric generation/consumption/netto fill, Brand gradient).
- **Meanwhile:** ask before using one; it needs a code token first.
- Logged: 2026-12-03, baseline.

### G-06 No radius, shadow or published spacing tokens in Foundations
- **Figma:** no radius variables, no effect styles; the Spacing collection (4px scale, equal to
  Tailwind's) is hidden from publishing (health finding DS-01).
- **Code:** `--radius` scale (`rounded-xs` 4 … `rounded-xl` 14), `shadow-xs` on buttons, `shadow-md`
  on popovers.
- **Meanwhile:** use the scales in DESIGN.md.
- Logged: 2026-12-03, baseline.

### G-07 Two headline sizes have no Tailwind size
- **Figma:** Headline 3 is 40/44, Headline 4 is 32/36.
- **Code:** nearest are `text-4xl` (36px) and `text-3xl` (30px).
- **Meanwhile:** use those, with `leading-11` and `leading-9`.
- Also: `docs/typography.md` lists `text-6xl` as 3.75rem; `index.css` sets 3.5rem / 4rem, which
  matches Headline 1.
- Logged: 2026-12-03, baseline.

### G-08 Button differs from Web app Library
- **Size:** Figma 12px side padding and UI/Medium (16px); code `px-4` (16px) and `text-sm` (14px).
- **Primary text:** Figma idle `--foreground-inverse-muted`; code `inverse-foreground`.
- **Secondary / ghost hover:** Figma `--background-dull`; code `border-subtle` (same in light,
  different in dark).
- **Focus:** Figma a `--background-disabled` stroke; code a `ring` (shadcn `oklch`) ring.
- **Missing in code:** *tertiary* (text-only; code's `link` variant is brand-coloured and
  underlined, which is not the same) and primary *Destructive=True*.
- **Missing in Figma:** code's `outline` and `link` variants, and sizes `sm`, `lg`.
- **Meanwhile:** use `default`, `secondary`, `ghost`; ask before a destructive or tertiary button.
- Logged: 2026-12-03, baseline.

### G-09 Tooltip differs
- **Figma:** `--border-subtle` fill, `--foreground` text, P2 Default (16/32), 4px 12px padding.
- **Code:** `bg-primary text-primary-foreground text-xs px-3 py-1.5`.
- **Meanwhile:** use the component as is.
- Logged: 2026-12-03, baseline.

### G-10 Components in Figma with no code component
- Alerts (the mirror branch has an `AlertBox` draft), Toggle-A / Toggle-L (code has `switch`),
  Nav search, Notification bell, Record button, AMCS alerts.
- **Meanwhile:** ask before building one.
- Logged: 2026-12-03, baseline.

### G-11 Cooling 800 and 900 are the same colour
- `Thermal/Cooling/800` and `/900` are both #111a28 in Figma, and so in code (`accent-f-800/900`).
  Probably a Figma typo.
- Logged: 2026-12-03, baseline.

### G-12 Port token only in code
- **Figma:** the Conning gauges draw port in orange, next to starboard in `constructive` green,
  without a semantic token for it.
- **Code:** `port` (`accent-a-500` in both modes), used by `HeelGauge`, `RudderGauge` and
  `ThrusterDialDisc`.
- **Meanwhile:** use `port` for the port side only. Fix: add it to Foundations › Semantic.
- Logged: 2026-12-18.

### G-13 No tokens for the teak deck
- **Figma:** the boat in the heel gauge has a teak gradient, #766A5C to #998B79.
- **Code:** the same hex values in `gauge.consts.ts`, allowed in `eslint.design.config.mjs`.
- **Decided (2026-12-18):** no token, because only this drawing uses them.
- Logged: 2026-12-18.

### G-14 No token for a dialog overlay
- **Code:** dialogs, drawers and the compact menu dim the page with near-black in both modes. No
  token is dark in both, so they use `bg-inverse-muted/80 dark:bg-muted/80`.
- **Meanwhile:** use that pair.
- Logged: 2026-12-18.

### G-15 No token for white paper
- **Code:** the printed manual needs pure white, which `background` (#fafafa) isn't. It uses the
  shadcn default `card` (see G-04), which is white in light mode; the page is always light.
- Logged: 2026-12-18.

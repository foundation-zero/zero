# Scripts

Node.js scripts that generate or convert zero-ui's code and data.

## Scripts

### `eslint/no-hardcoded-design-values.mjs`

An ESLint rule for DESIGN.md's Semantic-Only Rule. It reports hard-coded colours (hex, `rgb()`,
`oklch()` …), Tailwind palette and primitive colour classes (`text-red-500`, `bg-black/80`,
`fill-neutral-grey-500`) and arbitrary pixel or rem values (`p-[13px]`, `text-[10px]`). Relative
and layout values (`%`, `em`, `vh`, `calc()`, `var()`, grid templates) are allowed; mimics and
tests are exempt, and the rule's `allowedColors` option allows single hex colours that have no token on
purpose, such as the teak deck in the heel gauge.

It runs only in the design lint, outside `pnpm lint`. CI runs it as a separate step, which fails on any
hit:

```bash
pnpm lint:design
```

### `generate-mqtt-graphql-queries.ts`

Generates thrapp's definitions (`src/modules/thrapp/lib/definitions.generated.ts`) and its
MQTT GraphQL fragments (`mqtt-graphql-queries.generated.ts`) from the AsyncAPI Specs, the
marpower Spec from zero-data and the thrs-control Spec, plus the A+T processor's water
temperature from the A+T Spec as the seawater temperature (until ZERO-2922) and the DHW heat
pump's own readings from the Termodinamica Spec. It regenerates the Specs and the MQTT GraphQL
API's schema first (`just generate_specs`, which needs cargo), unless `--skip-specs` is given.

```bash
just generate_mqtt_graphql_queries
pnpm generate-mqtt-graphql-queries --skip-specs
```

Components are identified by their technical name and grouped by zero-data's modules. A
parameter's kind comes from the quantity the thrs-control Spec states for it (`x-quantity`); the
script fails on a number without a quantity it knows. `MQTT_GRAPHQL_LEFT_OUT` lists what the Specs
have that thrapp can't show.

It also writes the API's enums under `marpower` and `thrs` (`mqtt-graphql-enums.generated.ts`), as
TypeScript enums named after their GraphQL types (`ThrsControlTankState`). It reads them from the
committed `specs/schema.graphql`, the schema the API serves for the Specs, so their values are the
ones it serves (`IN_USE` for the Spec's `in use`). MQTT GraphQL's CI keeps that file in step with
the Specs (`just zero-mqtt-graphql/check_schema`).

### `convert-direction-arrows.ts`

Converts the raw, Figma-exported arrow `<path>`s in a mimic module's `DirectionArrows.vue` into `<line>` elements with a `marker-end` arrowhead, matching the hand-authored convention used across mimic modules.

**Usage:**

```bash
pnpm convert-direction-arrows <module>

# Example
pnpm convert-direction-arrows dc
```

`<module>` is the folder name under `src/modules/thrapp/mimics/modules/<module>/layers/DirectionArrows.vue`.

The DC converter groups share their layers in `dc-converter-pair`:

- `dc-fwd` and `dc-ugrid` have no `layers/` of their own, so the script fails for them. Run `pnpm convert-direction-arrows dc-converter-pair` instead; the arrows change for both groups and for the top half of `dc-aft`.
- `dc-aft/layers/DirectionArrows.vue` only holds the arrows of its lower half and its risers.

**What it does:**

1. Reads the module's `DirectionArrows.vue` and locates every `<path>` with `fill-opacity="0.55"` (the signature of a Figma-exported arrow: an end-cap square, a chevron, and a thin rectangle spanning the arrow's length).
2. Parses each path's `d` attribute (supports absolute `M`/`L`/`H`/`V`/`C` commands) to recover the rectangle's two endpoints and locate the chevron subpath (identified by its cubic-bezier `C` commands).
3. Determines which endpoint carries the arrowhead by finding the endpoint closest to the chevron, then emits `x1`/`y1`/`x2`/`y2` for a `<line>` with the arrowhead end as `x2`/`y2`.
4. Merges a shared `flows-dir-arrow` marker (using the `stroke-flows-pipe-arrow` token) into the file's `<defs>`, alongside any pre-existing defs (e.g. Figma reference-image patterns), and wraps all lines in a single `<g marker-end="url(#flows-dir-arrow)">`.
5. Preserves any non-arrow content (e.g. a reference-image `<rect>`) unchanged, and formats the result with oxfmt.

Paths without a detectable chevron are left untouched and reported as skipped — this can happen if the file mixes arrow paths with unrelated translucent shapes.

**Note:** this only handles the raw Figma export shape. Run it once per module right after pasting in the exported SVG, before any manual position tweaks.

/** A field of the fiber optics payload, as the adapter names it (`mm-` main mast, `mz-` mizzen). */
export type FiberOpticsField = string;

/** The UCUM units of the fields shown, as the AsyncAPI Spec gives them (`x-unit`). */
export type FiberOpticsUnit = "t" | "t.m" | "um/m" | "Cel" | "mm";

export const UNIT_LABELS: Record<FiberOpticsUnit, string> = {
  t: "t",
  "t.m": "t · m",
  "um/m": "µm/m",
  Cel: "°C",
  mm: "mm",
};

export type FiberOpticColumn = { titleKey: string; unit: FiberOpticsUnit };

/** One field per column of its card, or null where the row has no sensor for that column. */
export type FiberOpticRow = {
  label: string;
  fields: (FiberOpticsField | null)[];
};

export type FiberOpticCard = {
  titleKey: string;
  columns: FiberOpticColumn[];
  rows: FiberOpticRow[];
};

export type FiberOpticMastColumn = {
  titleKey: string;
  cards: FiberOpticCard[];
};

type Mast = "mm" | "mz";

const STRAIN_DIRECTIONS = ["fore", "side-port", "side-stbd", "aft-port", "aft-stbd"] as const;

const MAST_DEFLECTION_HEIGHTS = [100, 90, 80, 70, 60, 50, 40, 30, 20, 10, 0] as const;

const SPREADERS = [1, 2, 3, 4, 5] as const;

const STATIONS = [9, 8, 7, 6, 5, 4, 3, 2, 1] as const;

const bendingRows = (mast: Mast): FiberOpticRow[] =>
  STATIONS.map((station) => ({
    label: `S${station}`,
    fields: [
      `${mast}-mast-bending-moment-side-way-s${station}`,
      `${mast}-mast-bending-moment-fore-aft-s${station}`,
      `${mast}-mast-bending-strain-side-way-s${station}`,
      `${mast}-mast-bending-strain-fore-aft-s${station}`,
    ],
  }));

const sectionStrainRows = (mast: Mast): FiberOpticRow[] =>
  STATIONS.map((station) => ({
    label: `S${station}`,
    fields: STRAIN_DIRECTIONS.map((direction) => `${mast}-mast-strain-s${station}-${direction}`),
  }));

const longitudinalRows = (mast: Mast): FiberOpticRow[] =>
  STATIONS.map((station) => ({
    label: `S${station}`,
    fields: [
      `${mast}-mast-longitudinal-load-s${station}`,
      `${mast}-mast-longitudinal-strain-s${station}`,
    ],
  }));

const deflectionRow = (mast: Mast, label: string, suffix: string): FiberOpticRow => ({
  label,
  fields: [`${mast}-mast-sw-deflection${suffix}`, `${mast}-mast-fa-deflection${suffix}`],
});

const mastDeflectionRows = (mast: Mast): FiberOpticRow[] =>
  MAST_DEFLECTION_HEIGHTS.map((height) =>
    deflectionRow(mast, `${height}% Height`, String(height).padStart(3, "0")),
  );

const spreaderDeflectionRows = (mast: Mast): FiberOpticRow[] =>
  SPREADERS.map((spreader) => deflectionRow(mast, `Spreader ${spreader}`, `-spr${spreader}`));

const spreaderTempRows = (mast: Mast): FiberOpticRow[] =>
  (
    [
      [0, [null, "port", null]],
      [1, ["fore", "port", "stbd"]],
      [2, ["fore", "port", "stbd"]],
      [3, [null, "port", "stbd"]],
      [4, ["fore", "aft-port", "aft-stbd"]],
      [5, ["fore", "side-port", "side-stbd"]],
    ] as const
  ).map(([spreader, sides]) => ({
    label: `Spreader ${spreader}`,
    fields: sides.map((side) => side && `${mast}-mast-temperature-spr${spreader}-${side}`),
  }));

const riggingRows = (mast: Mast): FiberOpticRow[] =>
  ["d1", "d2", "d3", "d4", "d5", "v1"].map((stay) => ({
    label: stay.toUpperCase(),
    fields: [
      `${mast}-rigging-load-${stay}-port`,
      `${mast}-rigging-load-${stay}-stbd`,
      `${mast}-rigging-strain-${stay}-port`,
      `${mast}-rigging-strain-${stay}-stbd`,
    ],
  }));

const riggingSumRows = (mast: Mast): FiberOpticRow[] =>
  [1, 2, 3, 4].map((v) => ({
    label: `V${v} Sum`,
    fields: [`${mast}-rigging-sum-load-v${v}-port`, `${mast}-rigging-sum-load-v${v}-stbd`],
  }));

const riggingTempRows = (mast: Mast): FiberOpticRow[] =>
  ["d1", "d2", "d3", "d4", "d5", "v1"].map((stay) => ({
    label: stay.toUpperCase(),
    fields: [
      `${mast}-rigging-temperature-${stay}-port`,
      `${mast}-rigging-temperature-${stay}-stbd`,
    ],
  }));

const column = (name: string, unit: FiberOpticsUnit): FiberOpticColumn => ({
  titleKey: `fiberOptics.columns.${name}`,
  unit,
});

const card = (
  name: string,
  columns: FiberOpticColumn[],
  rows: FiberOpticRow[],
): FiberOpticCard => ({ titleKey: `fiberOptics.cards.${name}`, columns, rows });

const FORESTAY_CARD = card(
  "forestay",
  [column("load", "t"), column("strain", "um/m"), column("temperature", "Cel")],
  [
    {
      label: "Forestay",
      fields: [
        "mz-rigging-load-forestay",
        "mz-rigging-strain-forestay",
        "mz-rigging-temperature-forestay",
      ],
    },
  ],
);

const fiberCards = (mast: Mast): FiberOpticCard[] => [
  card(
    "bendingMomentStrain",
    [
      column("bendingMomentSideways", "t.m"),
      column("bendingMomentForeAft", "t.m"),
      column("bendingStrainSideways", "um/m"),
      column("bendingStrainForeAft", "um/m"),
    ],
    bendingRows(mast),
  ),
  card(
    "sectionStrain",
    [
      column("fore", "um/m"),
      column("pt", "um/m"),
      column("sb", "um/m"),
      column("ptAft", "um/m"),
      column("sbAft", "um/m"),
    ],
    sectionStrainRows(mast),
  ),
  card(
    "longitudinalLoadStrain",
    [column("longitudinalLoad", "t"), column("longitudinalStrain", "um/m")],
    longitudinalRows(mast),
  ),
  card(
    "mastDeflection",
    [column("sideways", "mm"), column("foreAft", "mm")],
    mastDeflectionRows(mast),
  ),
  card(
    "spreaderDeflection",
    [column("sideways", "mm"), column("foreAft", "mm")],
    spreaderDeflectionRows(mast),
  ),
  card(
    "riggingLoadStrain",
    [
      column("loadPt", "t"),
      column("loadSb", "t"),
      column("strainPt", "um/m"),
      column("strainSb", "um/m"),
    ],
    riggingRows(mast),
  ),
  card("riggingSumLoad", [column("pt", "t"), column("sb", "t")], riggingSumRows(mast)),
  ...(mast === "mz" ? [FORESTAY_CARD] : []),
  card(
    "spreaderTemperature",
    [column("fore", "Cel"), column("pt", "Cel"), column("sb", "Cel")],
    spreaderTempRows(mast),
  ),
  card("riggingTemperature", [column("pt", "Cel"), column("sb", "Cel")], riggingTempRows(mast)),
];

export const FIBER_OPTICS_COLUMNS: FiberOpticMastColumn[] = [
  { titleKey: "fiberOptics.columns.mizzenMast", cards: fiberCards("mz") },
  { titleKey: "fiberOptics.columns.mainMast", cards: fiberCards("mm") },
];

export const FIBER_OPTICS_FIELDS: FiberOpticsField[] = FIBER_OPTICS_COLUMNS.flatMap((mast) =>
  mast.cards.flatMap((card) => card.rows.flatMap((row) => row.fields)),
).filter((field) => field !== null);

/** The field's name in the MQTT GraphQL API: `mm-mast-fa-deflection100` → `mmMastFaDeflection100`. */
export function graphqlName(field: FiberOpticsField): string {
  return field.replace(/-(\w)/g, (_, first: string) => first.toUpperCase());
}

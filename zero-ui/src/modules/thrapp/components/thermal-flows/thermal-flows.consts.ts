import {
  Conditions,
  ExploreFlow,
  FlowNodeDefinition,
  FilterGroup,
  FilterOption,
  Filters,
  FlowNodeId,
  FlowRole,
  ModuleEnd,
  ModuleKey,
  Scenario,
  ScenarioId,
  TimeRange,
} from "./thermal-flows.types";

export const FLOW_NODES: FlowNodeDefinition[] = [
  { id: "pvt", role: "capture", module: "pvt" },
  { id: "dc", role: "capture", module: "dc" },
  { id: "thrusters", role: "capture", module: "thrusters" },
  { id: "drives", role: "capture", module: "drives" },
  { id: "shorePower", role: "capture", module: "drives-shorepower" },
  { id: "hvac", role: "generation", module: "dhw" },
  { id: "heatPump", role: "generation", module: "dhw" },
  { id: "pcmElements", role: "generation", module: "pcm" },
  { id: "pcm", role: "buffer", module: "pcm" },
  { id: "dhw", role: "buffer", module: "dhw" },
  { id: "adsorption", role: "conversion", module: "adsorption" },
  { id: "cooling", role: "use" },
  { id: "freshWater", role: "use" },
  { id: "hotWater", role: "use" },
  { id: "loss", role: "loss" },
  { id: "unmeasured", role: "unmeasured" },
];

export const SOURCE_ROLES: FlowRole[] = ["capture", "generation"];

export const OUTPUT_ROLES: FlowRole[] = ["use", "loss", "unmeasured"];

export const ROLE_COLUMN: Record<FlowRole, number> = {
  capture: 0,
  generation: 0,
  buffer: 1,
  conversion: 2,
  use: 3,
  loss: 3,
  unmeasured: 3,
};

export const ROLE_COLOR: Record<FlowRole, string> = {
  capture: "var(--thermalflows-capture)",
  generation: "var(--thermalflows-generation)",
  buffer: "var(--thermalflows-buffer)",
  conversion: "var(--thermalflows-conversion)",
  use: "var(--thermalflows-use)",
  loss: "var(--thermalflows-loss)",
  unmeasured: "var(--thermalflows-unmeasured)",
};

/** Sources below this share of heat in are folded into one "other" node, so labels don't stack. */
export const SMALL_SOURCE_SHARE = 0.03;

export const SANKEY_SIZE = { width: 1200, height: 500, top: 64, nodeWidth: 12, gap: 14 };

export const SANKEY_MARGIN = { left: 190, right: 190 };

export const SUNBURST_SIZE = 340;

export const TREEMAP_SIZE = { width: 640, height: 300 };

export const EXPLORE_FLOWS: ExploreFlow[] = ["in", "out", "both"];

export const EXPLORE_FORMS = ["both", "sunburst", "treemap"] as const;

export const VIEWS = ["asset", "module"] as const;

export const TIME_RANGES: TimeRange[] = ["live", "today", "day", "week"];

/** The fixed configurations are a moment at 13:00 today; the timeline ends there. */
export const NOW_HOUR = 13;

const daylight = (hour: number) => Math.max(0, Math.sin((Math.PI * (hour - 6.5)) / 13));

export const SCENARIOS: Record<ScenarioId, Scenario> = {
  lastWeek: {
    id: "lastWeek",
    estimated: false,
    period: "week",
    flows: [
      { source: "pcmElements", target: "pcm", kW: 19.9 },
      { source: "pcm", target: "freshWater", kW: 19.9 },
      { source: "dc", target: "dhw", kW: 0.3 },
      { source: "dc", target: "unmeasured", kW: 0.4 },
      { source: "shorePower", target: "unmeasured", kW: 0.5 },
      { source: "hvac", target: "dhw", kW: 0.1 },
      { source: "dhw", target: "hotWater", kW: 0.8 },
      { source: "thrusters", target: "loss", kW: 0.5, lost: true },
      { source: "pvt", target: "loss", kW: 0.3, lost: true },
      { source: "drives", target: "loss", kW: 0.2, lost: true },
    ],
    // The PCM elements are not metered yet; their input is estimated from their heat at COP 1.
    electricity: { pcmElements: 20.3, dc: 0.18, shorePower: 0.21, hvac: 0.81 },
    buffers: {
      pcm: { storedKWh: 21, capacityKWh: 42 },
      dhw: { storedKWh: 30, capacityKWh: 48, waterLevel: 0.92 },
    },
    replay: (hour) => {
      const day = Math.sin((2 * Math.PI * (hour - 6)) / 24);
      const dip = Math.floor(hour / 24) % 3 === 1 ? -3 : 0;
      return { heatIn: 19 + 2.5 * day + dip, delivered: 20.5 + 3 * day };
    },
  },
  sailing: {
    id: "sailing",
    estimated: true,
    period: "quarterHour",
    flows: [
      { source: "pvt", target: "pcm", kW: 6 },
      { source: "pvt", target: "loss", kW: 1.5 },
      { source: "pvt", target: "unmeasured", kW: 0.5 },
      { source: "thrusters", target: "pcm", kW: 5 },
      { source: "thrusters", target: "loss", kW: 1 },
      { source: "drives", target: "dhw", kW: 6 },
      { source: "drives", target: "pcm", kW: 2 },
      { source: "drives", target: "loss", kW: 1 },
      { source: "drives", target: "unmeasured", kW: 1 },
      { source: "dc", target: "dhw", kW: 3 },
      { source: "dc", target: "loss", kW: 1 },
      { source: "hvac", target: "dhw", kW: 3 },
      { source: "pcm", target: "adsorption", kW: 6 },
      { source: "pcm", target: "freshWater", kW: 3 },
      { source: "dhw", target: "hotWater", kW: 8 },
      { source: "adsorption", target: "cooling", kW: 3.6 },
      { source: "adsorption", target: "loss", kW: 2.4 },
    ],
    electricity: { pvt: 0.45, dc: 0.3, thrusters: 0.35, drives: 0.4, hvac: 1 },
    buffers: {
      pcm: { storedKWh: 30, capacityKWh: 42 },
      dhw: { storedKWh: 38, capacityKWh: 48, waterLevel: 0.88 },
    },
    replay: (hour) => {
      const underway = hour > 8 && hour < 18 ? 1 : 0;
      return {
        heatIn: 3 + 22 * underway + 6 * daylight(hour),
        delivered: 4 + 11 * underway + 3 * daylight(hour),
      };
    },
  },
  sunnyAnchor: {
    id: "sunnyAnchor",
    estimated: true,
    period: "quarterHour",
    flows: [
      { source: "pvt", target: "pcm", kW: 14 },
      { source: "pvt", target: "dhw", kW: 1.4 },
      { source: "pvt", target: "loss", kW: 6.6 },
      { source: "pvt", target: "unmeasured", kW: 2 },
      { source: "dc", target: "dhw", kW: 3 },
      { source: "hvac", target: "dhw", kW: 5 },
      { source: "pcm", target: "adsorption", kW: 8 },
      { source: "pcm", target: "freshWater", kW: 4 },
      { source: "dhw", target: "hotWater", kW: 5.5 },
      { source: "adsorption", target: "cooling", kW: 4.8 },
      { source: "adsorption", target: "loss", kW: 3.2 },
    ],
    electricity: { pvt: 0.99, dc: 0.26, hvac: 1.53 },
    buffers: {
      pcm: { storedKWh: 26, capacityKWh: 42 },
      dhw: { storedKWh: 34, capacityKWh: 48, waterLevel: 0.96 },
    },
    replay: (hour) => {
      const showers = (hour > 6 && hour < 9 ? 5 : 0) + (hour > 18 && hour < 21 ? 4 : 0);
      return { heatIn: 3 + 29 * daylight(hour), delivered: 3 + 11 * daylight(hour) + showers };
    },
  },
  coldShore: {
    id: "coldShore",
    estimated: true,
    period: "quarterHour",
    flows: [
      { source: "pvt", target: "pcm", kW: 1.5 },
      { source: "pcmElements", target: "pcm", kW: 4 },
      { source: "dc", target: "dhw", kW: 1 },
      { source: "shorePower", target: "dhw", kW: 1.5 },
      { source: "shorePower", target: "loss", kW: 0.5 },
      { source: "hvac", target: "dhw", kW: 2 },
      { source: "heatPump", target: "dhw", kW: 7 },
      { source: "heatPump", target: "unmeasured", kW: 1 },
      { source: "pcm", target: "freshWater", kW: 8 },
      { source: "dhw", target: "freshWater", kW: 5 },
      { source: "dhw", target: "hotWater", kW: 8 },
    ],
    electricity: {
      pvt: 0.15,
      dc: 0.15,
      shorePower: 0.2,
      hvac: 0.6,
      heatPump: 2.7,
      pcmElements: 4.1,
    },
    buffers: {
      pcm: { storedKWh: 14, capacityKWh: 42 },
      dhw: { storedKWh: 27, capacityKWh: 48, waterLevel: 0.9 },
    },
    replay: (hour) => {
      const peaks = (hour > 6 && hour < 9 ? 7 : 0) + (hour > 17 && hour < 21 ? 8 : 0);
      return { heatIn: 16 + 2 * Math.sin((2 * Math.PI * hour) / 24), delivered: 15 + peaks };
    },
  },
};

export const SCENARIO_IDS = Object.keys(SCENARIOS) as ScenarioId[];

export const FILTER_GROUPS: FilterGroup[] = ["context", "weather", "wind"];

export const FILTER_OPTIONS: Filters = {
  context: ["sailing", "motoring", "hydrogeneration", "anchor", "dock"],
  weather: ["sunny", "partlySunny", "cloudy"],
  wind: ["low", "medium", "high"],
};

export const NO_FILTERS: Filters = { context: [], weather: [], wind: [] };

/**
 * Share of the hours in each condition, a guess that stands in for the data the filters will
 * read: the header shows how many hours a choice keeps. Each group adds up to 1.
 */
export const FILTER_SHARE: Record<FilterOption, number> = {
  sailing: 0.3,
  motoring: 0.1,
  hydrogeneration: 0.05,
  anchor: 0.4,
  dock: 0.15,
  sunny: 0.4,
  partlySunny: 0.35,
  cloudy: 0.25,
  low: 0.45,
  medium: 0.4,
  high: 0.15,
};

/** Upper bound of the low and medium wind bands in knots of true wind (Beaufort 0–3, 4–5). */
export const WIND_LIMITS = { low: 10, medium: 21 };

/** Weather from the measured irradiance in W/m²: sunny above the first, cloudy below the second. */
export const IRRADIANCE_LIMITS = { sunny: 600, cloudy: 200 };

/** The conditions now in each configuration, for the header in Live. */
export const SCENARIO_CONDITIONS: Record<ScenarioId, Conditions> = {
  lastWeek: { context: "anchor", weather: "partlySunny", windKn: 9 },
  sailing: { context: "sailing", weather: "partlySunny", windKn: 14 },
  sunnyAnchor: { context: "anchor", weather: "sunny", windKn: 6 },
  coldShore: { context: "dock", weather: "cloudy", windKn: 18 },
};

export const OTHER_NODES: FlowNodeDefinition[] = [
  { id: "otherCapture", role: "capture" },
  { id: "otherGeneration", role: "generation" },
];

export const NODE_BY_ID = Object.fromEntries(
  [...FLOW_NODES, ...OTHER_NODES].map((node) => [node.id, node]),
) as Record<FlowNodeId, FlowNodeDefinition>;

/** The modules in flow order: capture modules first, then the PCM, the chiller and the DHW. */
export const MODULE_KEYS: ModuleKey[] = [
  "pvt",
  "thrusters",
  "dc",
  "drives",
  "pcm",
  "adsorption",
  "dhw",
];

/** The module each asset belongs to; generators belong to the circuit they heat. */
export const MODULE_OF: Partial<Record<FlowNodeId, ModuleKey>> = {
  pvt: "pvt",
  thrusters: "thrusters",
  dc: "dc",
  drives: "drives",
  shorePower: "drives",
  pcmElements: "pcm",
  pcm: "pcm",
  adsorption: "adsorption",
  hvac: "dhw",
  heatPump: "dhw",
  dhw: "dhw",
};

export const MODULE_ROLE: Record<ModuleKey, FlowRole> = {
  pvt: "capture",
  thrusters: "capture",
  dc: "capture",
  drives: "capture",
  pcm: "buffer",
  adsorption: "conversion",
  dhw: "buffer",
};

/** The end point each use or loss node folds into; both hot water uses are one consumption. */
export const END_OF: Partial<Record<FlowNodeId, ModuleEnd>> = {
  cooling: "cooling",
  freshWater: "hotWater",
  hotWater: "hotWater",
  loss: "seawater",
  unmeasured: "unmeasured",
};

export const MODULE_ENDS: ModuleEnd[] = [
  "cooling",
  "storage",
  "hotWater",
  "seawater",
  "unmeasured",
];

export const END_ROLE: Record<ModuleEnd, FlowRole> = {
  cooling: "use",
  storage: "buffer",
  hotWater: "use",
  seawater: "loss",
  unmeasured: "unmeasured",
};

export const MODULE_SANKEY = {
  /** Smallest chart widths, with and without the sources column. */
  minWidth: { sources: 1320, modules: 1100 },
  height: 520,
  /** Room above the top nodes for their labels. */
  top: 40,
  bottom: 12,
  /** Gaps between nodes labelled beside them, and above them. */
  gap: { side: 26, above: 44 },
  /** Where a generator sits before its module, as a share of the column spacing. */
  generatorOffset: 0.42,
};

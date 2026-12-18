import { MimicKey } from "@/modules/thrapp/router/mimics";

/** What a node does with heat; sets its column and its `--thermalflows-*` colour. */
export type FlowRole =
  | "capture"
  | "generation"
  | "buffer"
  | "conversion"
  | "use"
  | "loss"
  | "unmeasured";

export type FlowNodeId =
  | "pvt"
  | "dc"
  | "thrusters"
  | "drives"
  | "shorePower"
  | "hvac"
  | "heatPump"
  | "pcmElements"
  | "pcm"
  | "dhw"
  | "adsorption"
  | "cooling"
  | "freshWater"
  | "hotWater"
  | "loss"
  | "unmeasured"
  | "otherCapture"
  | "otherGeneration";

export type FlowNodeDefinition = {
  id: FlowNodeId;
  role: FlowRole;
  /** Mimic the node opens in the module view. */
  module?: MimicKey;
};

/** Heat moving from one node to the next, as an average in kW. */
export type Flow = {
  source: FlowNodeId;
  target: FlowNodeId;
  kW: number;
  /** The source gives off heat instead of capturing it (data rule D4). */
  lost?: boolean;
};

export type BufferState = {
  storedKWh: number;
  capacityKWh: number;
  /** Share of the tanks filled with water, for the hot water tanks. */
  waterLevel?: number;
};

export type ScenarioId = "lastWeek" | "sailing" | "sunnyAnchor" | "coldShore";

export type ReplayProfile = (hour: number) => { heatIn: number; delivered: number };

export type Scenario = {
  id: ScenarioId;
  /** Real data with the data rules applied, or an estimate. */
  estimated: boolean;
  period: "quarterHour" | "week";
  flows: Flow[];
  /** Electrical input per source in kWe; shared pumps are split by heat share. */
  electricity: Partial<Record<FlowNodeId, number>>;
  buffers: Record<"pcm" | "dhw", BufferState>;
  replay: ReplayProfile;
};

export type FlowSummary = {
  heatIn: number;
  heatOut: number;
  capture: number;
  generation: number;
  stored: number;
  fromStorage: number;
  use: number;
  loss: number;
  lostViaAssets: number;
  unmeasured: number;
  /** Heat into the adsorption chiller, and the cooling it delivers. */
  conversionIn: number;
  conversionOut: number;
  electricity: number;
  systemCop: number;
  deliveredCop: number;
  /** Capture as a share of the footprint: capture, generation and loss. */
  wasteHeatUsage: number;
  /** Share of the heat the capture assets give off that the system keeps. */
  wasteHeatCapture: number;
  /** Heat the capture assets give off that goes to sea instead. */
  wasteHeatLost: number;
  /** Unmeasured heat as a share of everything that comes in, rounded up to a whole percent. */
  balanceGap: number;
};

export type SourceRow = {
  id: FlowNodeId;
  role: FlowRole;
  kW: number;
  kWe?: number;
  cop?: number;
};

export type SankeyNode = {
  id: FlowNodeId;
  role: FlowRole;
  column: number;
  x: number;
  y: number;
  height: number;
  value: number;
  inflow: number;
  outflow: number;
  lost: boolean;
  /** Sources folded into this node, for the "other" node. */
  members: FlowNodeId[];
};

export type SankeyLink = Flow & {
  path: string;
  width: number;
  /** Vertical centre of the band at the source, for its label. */
  labelY: number;
};

export type SankeyLayout = {
  nodes: SankeyNode[];
  links: SankeyLink[];
  idle: FlowNodeId[];
  columnX: number[];
};

/** A slice of heat in or heat out, for the sunburst and the treemap. */
export type Segment = {
  key: string;
  role: FlowRole;
  kW: number;
  /** Translation key under `nodes` or `segments`, with its parameters. */
  label: { key: string; params?: Record<string, string> };
  /** Nodes whose bands the segment highlights in the Sankey. */
  nodes: FlowNodeId[];
};

export type Arc = Segment & { path: string; ring: number };

export type Tile = Segment & { x: number; y: number; width: number; height: number };

export type ExploreFlow = "in" | "out" | "both";

export type TimeRange = "live" | "today" | "day" | "week";

export type TimelineTick = { at: number; label: "clock" | "day" | "now" };

/** The stretch of time the timeline shows, in hours from today 00:00. */
export type TimelineWindow = {
  from: number;
  to: number;
  /** Data stops here: nothing is known about the rest of today yet. */
  dataUntil: number;
  /** The moment the page shows; absent when the page shows an average over the window. */
  cursor?: number;
  ticks: TimelineTick[];
};

/** What a chart tooltip says, and where on screen the pointer entered the mark. */
export type ChartTip = { key: string; title: string; detail?: string; x: number; y: number };

/** A module of the module overview; the drives and the shore power converter are one module. */
export type ModuleKey = "pvt" | "thrusters" | "dc" | "drives" | "pcm" | "adsorption" | "dhw";

/** Where heat leaves the module view. */
export type ModuleEnd = "cooling" | "storage" | "hotWater" | "seawater" | "unmeasured";

export type ModuleSankeyNode = {
  id: string;
  kind: "source" | "generator" | "module" | "end";
  role: FlowRole;
  /** Translation key under the thermal flows scope. */
  label: string;
  /** The module's mimic, opened on click. */
  module?: ModuleKey;
  /** The assets in the node, so the explore section can light it up. */
  assets: FlowNodeId[];
  /** Column index; generators sit beside their module, outside the columns. */
  column: number;
  x: number;
  y: number;
  height: number;
  value: number;
  inflow: number;
  outflow: number;
};

export type ModuleSankeyLink = {
  source: string;
  target: string;
  kW: number;
  path: string;
  width: number;
  sourceRole: FlowRole;
  targetRole: FlowRole;
};

export type ModuleSankeyLayout = {
  nodes: ModuleSankeyNode[];
  links: ModuleSankeyLink[];
  columnX: number[];
  headers: { key: "sources" | "distribution" | "consumption"; x: number }[];
};

/** What the boat was doing; the header's filters keep only the hours in the conditions picked. */
export type BoatContext = "sailing" | "motoring" | "hydrogeneration" | "anchor" | "dock";

export type Weather = "sunny" | "partlySunny" | "cloudy";

export type WindBand = "low" | "medium" | "high";

export type FilterGroup = "context" | "weather" | "wind";

export type FilterOption = BoatContext | Weather | WindBand;

/** The options picked per group; an empty group keeps every hour. */
export type Filters = Record<FilterGroup, FilterOption[]>;

/** The conditions now, shown read-only in Live, where there is nothing to filter. */
export type Conditions = { context: BoatContext; weather: Weather; windKn: number };

/** First and last day of a picked range, both whole days. */
export type DateRange = { from: Date; to: Date };

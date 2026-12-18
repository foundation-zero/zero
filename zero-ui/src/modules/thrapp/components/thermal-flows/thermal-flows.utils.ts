import { groupBy, sortBy, sum, sumBy } from "lodash";
import {
  END_OF,
  END_ROLE,
  FILTER_GROUPS,
  FILTER_SHARE,
  FLOW_NODES,
  MODULE_ENDS,
  MODULE_KEYS,
  MODULE_OF,
  MODULE_ROLE,
  MODULE_SANKEY,
  NODE_BY_ID,
  OUTPUT_ROLES,
  ROLE_COLUMN,
  SANKEY_MARGIN,
  SANKEY_SIZE,
  SMALL_SOURCE_SHARE,
  SOURCE_ROLES,
  WIND_LIMITS,
} from "./thermal-flows.consts";
import {
  Arc,
  DateRange,
  Filters,
  Flow,
  FlowNodeId,
  FlowRole,
  FlowSummary,
  ModuleKey,
  ModuleSankeyLayout,
  ModuleSankeyLink,
  ModuleSankeyNode,
  SankeyLayout,
  SankeyLink,
  SankeyNode,
  Scenario,
  Segment,
  SourceRow,
  Tile,
  TimelineTick,
  TimelineWindow,
  TimeRange,
  WindBand,
} from "./thermal-flows.types";

const BUFFERS = ["pcm", "dhw"] as const;

const MIN_NODE_HEIGHT = 3;

const roleOf = (id: FlowNodeId) => NODE_BY_ID[id].role;

const isSource = (id: FlowNodeId) => SOURCE_ROLES.includes(roleOf(id));

const sumFlows = (flows: Flow[], keep: (flow: Flow) => boolean) => sumBy(flows.filter(keep), "kW");

/** Net heat into each buffer: positive while charging, negative while discharging. */
export function bufferNet(flows: Flow[]) {
  return Object.fromEntries(
    BUFFERS.map((id) => [
      id,
      sumFlows(flows, (f) => f.target === id) - sumFlows(flows, (f) => f.source === id),
    ]),
  ) as Record<(typeof BUFFERS)[number], number>;
}

/** The page's KPIs, all derived from the flows and the electrical input. */
export function summarise({ flows, electricity }: Scenario): FlowSummary {
  const fromRole = (role: FlowRole) => sumFlows(flows, (f) => !f.lost && roleOf(f.source) === role);
  const intoRole = (role: FlowRole) => sumFlows(flows, (f) => roleOf(f.target) === role);

  const capture = fromRole("capture");
  const generation = fromRole("generation");
  const nets = Object.values(bufferNet(flows));
  const stored = sumBy(nets, (net) => Math.max(0, net));
  const fromStorage = sumBy(nets, (net) => Math.max(0, -net));
  const use = intoRole("use");
  const loss = intoRole("loss");
  const unmeasured = intoRole("unmeasured");
  const lostViaAssets = sumFlows(flows, (f) => !!f.lost);
  const captureToLoss = sumFlows(
    flows,
    (f) => !f.lost && roleOf(f.source) === "capture" && f.target === "loss",
  );
  const kWe = sum(Object.values(electricity));
  const heatIn = capture + generation;
  const gross = capture + lostViaAssets;

  return {
    heatIn,
    heatOut: use + loss + unmeasured,
    capture,
    generation,
    stored,
    fromStorage,
    use,
    loss,
    lostViaAssets,
    unmeasured,
    conversionIn: intoRole("conversion"),
    conversionOut: sumFlows(
      flows,
      (f) => roleOf(f.source) === "conversion" && roleOf(f.target) === "use",
    ),
    electricity: kWe,
    systemCop: kWe ? heatIn / kWe : 0,
    deliveredCop: kWe ? use / kWe : 0,
    wasteHeatUsage: capture / (capture + generation + loss || 1),
    wasteHeatCapture: gross ? (capture - captureToLoss) / gross : 0,
    wasteHeatLost: captureToLoss + lostViaAssets,
    balanceGap: Math.ceil((unmeasured / (heatIn + fromStorage || 1)) * 100),
  };
}

/** One row per source that gives heat, largest first, with its electrical input and COP. */
export function sourceRows({ flows, electricity }: Scenario): SourceRow[] {
  return FLOW_NODES.filter(({ id }) => isSource(id))
    .map(({ id, role }) => {
      const kW = sumFlows(flows, (f) => f.source === id && !f.lost);
      const kWe = electricity[id];
      return { id, role, kW, kWe, cop: kWe && kW ? kW / kWe : undefined };
    })
    .filter(({ kW }) => kW > 0)
    .toSorted((a, b) => b.kW - a.kW);
}

/** Folds sources below `SMALL_SOURCE_SHARE` of the total into one node per role. */
export function foldSmallSources(flows: Flow[]): { flows: Flow[]; folded: FlowNodeId[] } {
  const total = sumFlows(flows, (f) => isSource(f.source));
  const bySource = groupBy(
    flows.filter((f) => isSource(f.source)),
    "source",
  );
  const small = Object.entries(bySource)
    .filter(([, own]) => sumBy(own, "kW") < total * SMALL_SOURCE_SHARE)
    .map(([id]) => id as FlowNodeId);
  // Folding a single source only renames it.
  const foldable = small.filter((id) => small.filter((s) => roleOf(s) === roleOf(id)).length > 1);
  if (!foldable.length) {
    return { flows, folded: [] };
  }

  const rename = (id: FlowNodeId): FlowNodeId =>
    foldable.includes(id) ? (roleOf(id) === "capture" ? "otherCapture" : "otherGeneration") : id;
  const merged = groupBy(
    flows.map((f) => ({ ...f, source: rename(f.source) })),
    (f) => `${f.source}>${f.target}>${!!f.lost}`,
  );
  return {
    flows: Object.values(merged).map((group) => ({ ...group[0], kW: sumBy(group, "kW") })),
    folded: foldable,
  };
}

const bandPath = (x0: number, y0: number, x1: number, y1: number, width: number) => {
  const xm = (x0 + x1) / 2;
  return [
    `M${x0} ${y0}C${xm} ${y0} ${xm} ${y1} ${x1} ${y1}`,
    `L${x1} ${y1 + width}C${xm} ${y1 + width} ${xm} ${y0 + width} ${x0} ${y0 + width}Z`,
  ].join("");
};

/**
 * Lays out the Sankey in four role columns: capture and generation, buffer, conversion, and use
 * with loss. Every non-source node is always drawn, so an idle buffer or chiller stays visible.
 */
export function layoutSankey(
  scenario: Scenario,
  fold = true,
  width = SANKEY_SIZE.width,
): SankeyLayout {
  const { height, top, nodeWidth, gap } = SANKEY_SIZE;
  const { flows, folded } = fold
    ? foldSmallSources(scenario.flows)
    : { flows: scenario.flows, folded: [] };

  const sources = FLOW_NODES.filter(({ id }) => isSource(id));
  const active = new Set(flows.flatMap((f) => [f.source, f.target]));
  const idle = sources.map(({ id }) => id).filter((id) => !active.has(id) && !folded.includes(id));
  const ids: FlowNodeId[] = [
    ...sources.map(({ id }) => id).filter((id) => active.has(id)),
    ...(["otherCapture", "otherGeneration"] as const).filter((id) => active.has(id)),
    ...FLOW_NODES.filter(({ id }) => !isSource(id)).map(({ id }) => id),
  ];

  const nodes: SankeyNode[] = ids.map((id) => {
    const inflow = sumFlows(flows, (f) => f.target === id);
    const outflow = sumFlows(flows, (f) => f.source === id);
    const own = flows.filter((f) => f.source === id);
    return {
      id,
      role: roleOf(id),
      column: ROLE_COLUMN[roleOf(id)],
      x: 0,
      y: 0,
      height: 0,
      value: Math.max(inflow, outflow),
      inflow,
      outflow,
      lost: own.length > 0 && own.every((f) => f.lost),
      members: id.startsWith("other") ? folded.filter((m) => roleOf(m) === roleOf(id)) : [],
    };
  });

  const columns = [0, 1, 2, 3].map((column) => nodes.filter((n) => n.column === column));
  const usable = (column: SankeyNode[]) =>
    height -
    top -
    gap * (column.length - 1) -
    MIN_NODE_HEIGHT * column.filter((n) => !n.value).length;
  const scale = Math.min(
    ...columns
      .filter((column) => sumBy(column, "value") > 0)
      .map((column) => usable(column) / sumBy(column, "value")),
  );

  const inner = width - SANKEY_MARGIN.left - SANKEY_MARGIN.right;
  const columnX = columns.map((_, i) => SANKEY_MARGIN.left + (i * (inner - nodeWidth)) / 3);
  columns.forEach((column, i) => {
    const heights = column.map((n) => Math.max(MIN_NODE_HEIGHT, n.value * scale));
    const spare = height - top - sum(heights);
    const spacing = column.length > 1 ? Math.min(48, spare / (column.length - 1)) : 0;
    column.reduce((y, node, j) => {
      Object.assign(node, { x: columnX[i], y, height: heights[j] });
      return y + heights[j] + spacing;
    }, top);
  });

  const byId = Object.fromEntries(nodes.map((n) => [n.id, n])) as Record<FlowNodeId, SankeyNode>;
  const sourceOffset = new Map<FlowNodeId, number>();
  const targetOffset = new Map<FlowNodeId, number>();
  const links: SankeyLink[] = flows
    .toSorted((a, b) => byId[a.target].y - byId[b.target].y || byId[a.source].y - byId[b.source].y)
    .map((flow) => {
      const source = byId[flow.source];
      const target = byId[flow.target];
      const linkWidth = flow.kW * scale;
      const y0 = source.y + (sourceOffset.get(source.id) ?? 0);
      sourceOffset.set(source.id, (sourceOffset.get(source.id) ?? 0) + linkWidth);
      return { flow, source, target, linkWidth, y0 };
    })
    .toSorted((a, b) => a.source.y - b.source.y || a.y0 - b.y0)
    .map(({ flow, source, target, linkWidth, y0 }) => {
      const y1 = target.y + (targetOffset.get(target.id) ?? 0);
      targetOffset.set(target.id, (targetOffset.get(target.id) ?? 0) + linkWidth);
      return {
        ...flow,
        width: linkWidth,
        labelY: y0 + linkWidth / 2,
        path: bandPath(source.x + nodeWidth, y0, target.x, y1, linkWidth),
      };
    });

  return { nodes, links, idle, columnX };
}

const sourceLabel = (id: FlowNodeId) => ({ key: `nodes.${id}` });

/** Heat in by role, then by source; buffers that discharge count as heat in. */
export function heatInSegments(scenario: Scenario): Segment[][] {
  const rows = sourceRows(scenario);
  const nets = bufferNet(scenario.flows);
  const discharging = BUFFERS.filter((id) => nets[id] < 0);
  const roles: Segment[] = [
    ...SOURCE_ROLES.map((role) => ({
      key: role,
      role,
      kW: sumBy(
        rows.filter((r) => r.role === role),
        "kW",
      ),
      label: { key: `roles.${role}` },
      nodes: rows.filter((r) => r.role === role).map((r) => r.id),
    })),
    {
      key: "fromStorage",
      role: "buffer" as const,
      kW: sumBy(discharging, (id) => -nets[id]),
      label: { key: "segments.fromStorage" },
      nodes: [...discharging],
    },
  ].filter((s) => s.kW > 0);
  const assets: Segment[] = [
    ...SOURCE_ROLES.flatMap((role) =>
      rows
        .filter((r) => r.role === role)
        .map((r) => ({ key: r.id, role, kW: r.kW, label: sourceLabel(r.id), nodes: [r.id] })),
    ),
    ...discharging.map((id) => ({
      key: id,
      role: "buffer" as const,
      kW: -nets[id],
      label: sourceLabel(id),
      nodes: [id],
    })),
  ];
  return [roles, assets];
}

/** Heat out by use, storage, loss and unmeasured, then by destination or by the asset it leaves. */
export function heatOutSegments({ flows }: Scenario): Segment[][] {
  const nets = bufferNet(flows);
  const charging = BUFFERS.filter((id) => nets[id] > 0);
  const into = (id: FlowNodeId) => sumFlows(flows, (f) => f.target === id);
  const uses = FLOW_NODES.filter(({ role }) => role === "use").map(({ id }) => id);
  const lossBySource = Object.entries(
    groupBy(
      flows.filter((f) => f.target === "loss"),
      "source",
    ),
  ).map(([source, own]) => ({ source: source as FlowNodeId, kW: sumBy(own, "kW") }));

  const groups: Segment[] = [
    { key: "use", role: "use" as const, kW: sumBy(uses, into), nodes: uses },
    {
      key: "stored",
      role: "buffer" as const,
      kW: sumBy(charging, (id) => nets[id]),
      nodes: [...charging],
    },
    { key: "loss", role: "loss" as const, kW: into("loss"), nodes: ["loss" as const] },
    {
      key: "unmeasured",
      role: "unmeasured" as const,
      kW: into("unmeasured"),
      nodes: ["unmeasured" as const],
    },
  ]
    .map((s) => ({ ...s, label: { key: `segments.${s.key}` } }))
    .filter((s) => s.kW > 0);

  const parts: Segment[] = [
    ...uses.map((id) => ({
      key: id,
      role: "use" as const,
      kW: into(id),
      label: sourceLabel(id),
      nodes: [id],
    })),
    ...charging.map((id) => ({
      key: `${id}-stored`,
      role: "buffer" as const,
      kW: nets[id],
      label: sourceLabel(id),
      nodes: [id],
    })),
    ...lossBySource
      .toSorted((a, b) => b.kW - a.kW)
      .map(({ source, kW }) => ({
        key: `loss-${source}`,
        role: "loss" as const,
        kW,
        label: { key: "segments.lossVia", params: { asset: source } },
        nodes: [source, "loss" as const],
      })),
    {
      key: "unmeasured-part",
      role: "unmeasured" as const,
      kW: into("unmeasured"),
      label: sourceLabel("unmeasured"),
      nodes: ["unmeasured" as const],
    },
  ].filter((s) => s.kW > 0);

  return [groups, parts];
}

const polar = (r: number, angle: number) => [r * Math.cos(angle), r * Math.sin(angle)];

/** SVG path of a ring segment around (0, 0), angles in radians clockwise from 3 o'clock. */
export function arcPath(r0: number, r1: number, a0: number, a1: number): string {
  // A full circle has the same start and end point, so it is drawn as two halves.
  if (a1 - a0 >= 2 * Math.PI - 1e-6) {
    const mid = a0 + Math.PI;
    return `${arcPath(r0, r1, a0, mid)}${arcPath(r0, r1, mid, a1)}`;
  }
  const large = a1 - a0 > Math.PI ? 1 : 0;
  const [x0, y0] = polar(r1, a0);
  const [x1, y1] = polar(r1, a1);
  const [x2, y2] = polar(r0, a1);
  const [x3, y3] = polar(r0, a0);
  const f = (n: number) => n.toFixed(2);
  return [
    `M${f(x0)} ${f(y0)}A${r1} ${r1} 0 ${large} 1 ${f(x1)} ${f(y1)}`,
    `L${f(x2)} ${f(y2)}A${r0} ${r0} 0 ${large} 0 ${f(x3)} ${f(y3)}Z`,
  ].join("");
}

/** Ring segments over [start, start + span], each ring scaled to the same total. */
export function ringArcs(
  rings: Segment[][],
  start: number,
  span: number,
  radii: [number, number][],
): Arc[] {
  const total = sumBy(rings[0], "kW") || 1;
  const pad = 0.006;
  return rings.flatMap((segments, ring) => {
    let angle = start;
    return segments.map((segment) => {
      const a0 = angle;
      angle += (span * segment.kW) / total;
      const [r0, r1] = radii[ring];
      return {
        ...segment,
        ring,
        path: arcPath(r0, r1, a0 + pad, Math.max(a0 + pad * 2, angle - pad)),
      };
    });
  });
}

/** One column per group, as wide as its share; its parts stack inside it. */
export function sliceTreemap(groups: Segment[], parts: Segment[], width: number, height: number) {
  const total = sumBy(groups, "kW") || 1;
  let x = 0;
  return groups.flatMap((group): Tile[] => {
    const columnWidth = (width * group.kW) / total;
    const own = parts.filter((p) => p.role === group.role);
    const ownTotal = sumBy(own, "kW") || 1;
    let y = 0;
    const tiles = own.map((part) => {
      const tileHeight = (height * part.kW) / ownTotal;
      const tile = { ...part, x, y, width: columnWidth, height: tileHeight };
      y += tileHeight;
      return tile;
    });
    x += columnWidth;
    return tiles;
  });
}

const CLOCK_STEP = 6;

/** What the timeline shows for a time range: the hours, the ticks and where the cursor sits. */
export function timelineWindow(range: TimeRange, now: number): TimelineWindow {
  const span = range === "week" ? 168 : 24;
  const from = range === "today" ? 0 : now - span;
  const to = range === "today" ? 24 : now;
  const step = range === "week" ? 24 : CLOCK_STEP;
  const ticks: TimelineTick[] = [];
  for (let at = Math.ceil(from / step) * step; at <= to; at += step) {
    // Ticks hugging the window's open edges would collide with its first or last label.
    if (range === "today" || (at > from && at < to)) {
      ticks.push({ at, label: range === "week" ? "day" : "clock" });
    }
  }
  if (range === "day" || range === "week") {
    ticks.push({ at: now, label: "now" });
  }
  const live = range === "live" || range === "today";
  return { from, to, dataUntil: Math.min(now, to), cursor: live ? now : undefined, ticks };
}

/** Heat in and delivered at an hour from today 00:00, from the scenario's daily or weekly profile. */
export function profileAt({ period, replay }: Scenario, hour: number, now: number) {
  return period === "week" ? replay(168 - (now - hour)) : replay(((hour % 24) + 24) % 24);
}

/** Area and line paths through `points` (x in [0, 1], value in kW), scaled to `max` kW. */
export function timelinePaths(
  points: { x: number; value: number }[],
  width: number,
  height: number,
  max: number,
): { line: string; area: string } {
  if (!points.length) {
    return { line: "", area: "" };
  }
  const xy = points.map(({ x, value }) => [
    (x * width).toFixed(1),
    (height - (Math.min(value, max) / max) * height).toFixed(1),
  ]);
  const line = `M${xy.map(([x, y]) => `${x} ${y}`).join("L")}`;
  return { line, area: `${line}L${xy[xy.length - 1][0]} ${height}L${xy[0][0]} ${height}Z` };
}

export const isOutput = (role: FlowRole) => OUTPUT_ROLES.includes(role);

/** Moves label centres apart by at least `gap`, keeping them in [min, max] and in order. */
export function spreadLabels(centres: number[], gap: number, min: number, max: number) {
  const down = centres.reduce<number[]>(
    (placed, y, i) => [...placed, i ? Math.max(y, placed[i - 1] + gap) : Math.max(y, min)],
    [],
  );
  return down.reduceRight<number[]>((placed, y, i) => {
    const below = placed[0];
    placed.unshift(i === down.length - 1 ? Math.min(y, max) : Math.min(y, below - gap));
    return placed;
  }, []);
}

type ModuleNodeSpec = Omit<ModuleSankeyNode, "x" | "y" | "height" | "value" | "inflow" | "outflow">;

const CAPTURE_MODULES = MODULE_KEYS.filter((key) => MODULE_ROLE[key] === "capture");

/** How each column stacks its nodes: spread over the height, or held to the top or bottom. */
type ColumnAlign = "spread" | "top" | "bottom";

/**
 * Lays out the module view: every module once, in the order heat passes through them. The
 * capture modules feed the PCM and the DHW, the PCM feeds the chiller and the DHW, and the chiller's
 * waste heat goes back into the DHW. Generators sit just before the module they heat. A charging
 * buffer ends in Storage and a discharging one starts from From storage, so the chart balances.
 * With `sources`, a first column shows the assets that feed each capture module.
 */
export function layoutModuleSankey(
  { flows }: Scenario,
  sources: boolean,
  width = MODULE_SANKEY.minWidth[sources ? "sources" : "modules"],
): ModuleSankeyLayout {
  const { nodeWidth } = SANKEY_SIZE;
  const { height, top, bottom, gap, generatorOffset } = MODULE_SANKEY;

  const edges = new Map<string, number>();
  const add = (source: string, target: string, kW: number) => {
    const key = `${source}>${target}`;
    edges.set(key, (edges.get(key) ?? 0) + kW);
  };

  const generatorId = (asset: FlowNodeId) =>
    sources ? `generator:${asset}` : `generator:${MODULE_OF[asset]}`;
  const endpointOf = (asset: FlowNodeId) => {
    const module = MODULE_OF[asset];
    return module ? `module:${module}` : `end:${END_OF[asset]}`;
  };

  // Heat from an asset enters its module first, so each generator and source has one band.
  for (const flow of flows) {
    const role = roleOf(flow.source);
    const module = `module:${MODULE_OF[flow.source]}`;
    const target = endpointOf(flow.target);
    if (target !== module) {
      add(module, target, flow.kW);
    }
    if (role === "generation") {
      add(generatorId(flow.source), module, flow.kW);
    } else if (sources && role === "capture") {
      add(`source:${flow.source}`, module, flow.kW);
    }
  }
  const nets = bufferNet(flows);
  for (const buffer of BUFFERS) {
    if (nets[buffer] > 0) {
      add(`module:${buffer}`, "end:storage", nets[buffer]);
    } else if (nets[buffer] < 0) {
      add("source:fromStorage", `module:${buffer}`, -nets[buffer]);
    }
  }
  const used = new Set([...edges.keys()].flatMap((key) => key.split(">")));

  const moduleSpec = (key: ModuleKey, column: number): ModuleNodeSpec => ({
    id: `module:${key}`,
    kind: "module",
    role: MODULE_ROLE[key],
    label: `moduleView.nodes.${key}`,
    module: key,
    assets: FLOW_NODES.filter((n) => MODULE_OF[n.id] === key).map((n) => n.id),
    column,
  });
  const fromStorage: ModuleNodeSpec[] = used.has("source:fromStorage")
    ? [
        {
          id: "source:fromStorage",
          kind: "source",
          role: "buffer",
          label: "moduleView.nodes.fromStorage",
          assets: [...BUFFERS],
          column: 0,
        },
      ]
    : [];
  const assetSources: ModuleNodeSpec[] = sources
    ? sortBy(
        FLOW_NODES.filter((n) => n.role === "capture"),
        (n) => MODULE_KEYS.indexOf(MODULE_OF[n.id]!),
      ).map((n) => ({
        id: `source:${n.id}`,
        kind: "source",
        role: "capture",
        label: `nodes.${n.id}`,
        assets: [n.id],
        column: 0,
      }))
    : [];
  const first = sources ? 1 : 0;
  const ends: ModuleNodeSpec[] = MODULE_ENDS.filter(
    (end) => end === "cooling" || end === "hotWater" || used.has(`end:${end}`),
  ).map((end) => ({
    id: `end:${end}`,
    kind: "end",
    role: END_ROLE[end],
    label: `moduleView.nodes.${end}`,
    assets: FLOW_NODES.filter((n) => END_OF[n.id] === end).map((n) => n.id),
    column: first + 4,
  }));
  const generators: ModuleNodeSpec[] = FLOW_NODES.filter((n) => n.role === "generation")
    .map((n) => generatorId(n.id))
    .filter((id, i, ids) => used.has(id) && ids.indexOf(id) === i)
    .map((id) => {
      const key = id.slice("generator:".length);
      const grouped = MODULE_KEYS.includes(key as ModuleKey);
      return {
        id,
        kind: "generator",
        role: "generation",
        label: grouped ? `moduleView.generators.${key}` : `moduleView.nodes.${key}`,
        assets: grouped
          ? FLOW_NODES.filter((n) => n.role === "generation" && MODULE_OF[n.id] === key).map(
              (n) => n.id,
            )
          : [key as FlowNodeId],
        column: -1,
      };
    });

  const column = (specs: ModuleNodeSpec[], align: ColumnAlign, columnGap = 0) => ({
    specs,
    align,
    gap: columnGap,
  });
  const columns = [
    ...(sources ? [column([...assetSources, ...fromStorage], "spread", gap.side)] : []),
    column(
      [...CAPTURE_MODULES.map((key) => moduleSpec(key, first)), ...(sources ? [] : fromStorage)],
      "spread",
      sources ? gap.above : gap.side,
    ),
    column([moduleSpec("pcm", first + 1)], "top"),
    column([moduleSpec("adsorption", first + 2)], "top"),
    column([moduleSpec("dhw", first + 3)], "bottom"),
    column(ends, "spread", gap.side),
  ];

  const links = [...edges].map(([key, kW]) => {
    const [source, target] = key.split(">");
    return { source, target, kW };
  });
  const sumWhere = (keep: (l: (typeof links)[number]) => boolean) =>
    sumBy(links.filter(keep), "kW");
  const valueOf = (spec: ModuleNodeSpec) => {
    const inflow = sumWhere((l) => l.target === spec.id);
    const outflow = sumWhere((l) => l.source === spec.id);
    return { inflow, outflow, value: Math.max(inflow, outflow) };
  };

  const usable = height - top - bottom;
  const scale = Math.min(
    ...columns.map(({ specs, gap: columnGap }) => {
      const total = sumBy(specs, (spec) => valueOf(spec).value);
      return total ? (usable - columnGap * (specs.length - 1)) / total : Infinity;
    }),
  );
  const step =
    (width - SANKEY_MARGIN.left - SANKEY_MARGIN.right - nodeWidth) / (columns.length - 1);
  const columnX = columns.map((_, i) => SANKEY_MARGIN.left + i * step);

  const nodes: ModuleSankeyNode[] = columns.flatMap(({ specs, align, gap: columnGap }, i) => {
    const sized = specs.map((spec) => {
      const flow = valueOf(spec);
      return { ...spec, ...flow, height: Math.max(flow.value * scale, MIN_NODE_HEIGHT) };
    });
    const total = sumBy(sized, "height");
    const spread =
      sized.length > 1 ? Math.min((usable - total) / (sized.length - 1), columnGap * 3) : 0;
    let y =
      align === "top"
        ? top
        : align === "bottom"
          ? height - bottom - total
          : top + (usable - total - spread * (sized.length - 1)) / 2;
    return sized.map((node) => {
      const placed = { ...node, x: columnX[i], y };
      y += node.height + spread;
      return placed;
    });
  });

  // Bands stack at each end in the order of the node at their other end, so they cross least.
  const placing = links.map((link) => ({ ...link, y0: 0, y1: 0 }));
  const byId = new Map<string, ModuleSankeyNode>(nodes.map((n) => [n.id, n]));
  const centre = (id: string) => {
    const node = byId.get(id);
    return node ? node.y + node.height / 2 : 0;
  };
  const isGenerator = (id: string) => id.startsWith("generator:");

  // Inflows stack top to bottom; generators enter at the bottom and sit level with their band.
  for (const node of nodes) {
    let offset = node.y;
    const inflows = placing
      .filter((l) => l.target === node.id)
      .sort(
        (a, b) =>
          (isGenerator(a.source) ? Infinity : centre(a.source)) -
          (isGenerator(b.source) ? Infinity : centre(b.source)),
      );
    for (const link of inflows) {
      link.y1 = offset;
      const generator = generators.find((spec) => spec.id === link.source);
      if (generator) {
        const flow = valueOf(generator);
        byId.set(generator.id, {
          ...generator,
          ...flow,
          x: node.x - step * generatorOffset,
          y: offset,
          height: Math.max(flow.value * scale, MIN_NODE_HEIGHT),
        });
      }
      offset += link.kW * scale;
    }
  }
  const allNodes = [...byId.values()];

  for (const node of allNodes) {
    let offset = node.y;
    const outflows = placing
      .filter((l) => l.source === node.id)
      .sort((a, b) => centre(a.target) - centre(b.target));
    for (const link of outflows) {
      link.y0 = offset;
      offset += link.kW * scale;
    }
  }

  const moduleLinks = placing.map(({ source, target, kW, y0, y1 }): ModuleSankeyLink => {
    const from = byId.get(source)!;
    const to = byId.get(target)!;
    const linkWidth = kW * scale;
    return {
      source,
      target,
      kW,
      width: linkWidth,
      path: bandPath(from.x + nodeWidth, y0, to.x, y1, linkWidth),
      sourceRole: from.role,
      targetRole: to.role,
    };
  });

  return {
    nodes: allNodes,
    links: moduleLinks,
    columnX,
    headers: [
      { key: "sources", x: 0 },
      { key: "distribution", x: columnX[first] },
      { key: "consumption", x: columnX[columnX.length - 1] },
    ],
  };
}

/** The wind band of a true wind speed in knots. */
export function windBand(knots: number): WindBand {
  if (knots <= WIND_LIMITS.low) {
    return "low";
  }
  return knots <= WIND_LIMITS.medium ? "medium" : "high";
}

const DAY_MS = 24 * 3600 * 1000;

/** Whole days from the first to the last day of a range, both counted. */
export function rangeDays({ from, to }: DateRange) {
  const day = (date: Date) => Date.UTC(date.getFullYear(), date.getMonth(), date.getDate());
  return Math.round((day(to) - day(from)) / DAY_MS) + 1;
}

/** Hours a time range covers; Live is a moment. */
export function rangeHours(range: TimeRange, dates: DateRange | null, now: number) {
  if (dates) {
    return rangeDays(dates) * 24;
  }
  return { live: 0, today: now, day: 24, week: 168 }[range];
}

/**
 * Hours of `hours` that match the filters, to the half hour. The share per condition is a guess
 * (FILTER_SHARE) and the groups are taken as independent; an empty group keeps every hour.
 */
export function matchingHours(filters: Filters, hours: number) {
  const share = FILTER_GROUPS.reduce(
    (product, group) =>
      filters[group].length
        ? product * sum(filters[group].map((option) => FILTER_SHARE[option]))
        : product,
    1,
  );
  return Math.round(hours * share * 2) / 2;
}

/** A range of days as "1 – 14 Dec 2026", naming the month and year once when they are shared. */
export function formatDateRange({ from, to }: DateRange, locale = "en-GB") {
  const format = (date: Date, parts: Intl.DateTimeFormatOptions) =>
    new Intl.DateTimeFormat(locale, parts).format(date);
  const full = format(to, { day: "numeric", month: "short", year: "numeric" });
  if (rangeDays({ from, to }) === 1) {
    return full;
  }
  const sameYear = from.getFullYear() === to.getFullYear();
  const start =
    sameYear && from.getMonth() === to.getMonth()
      ? String(from.getDate())
      : format(
          from,
          sameYear
            ? { day: "numeric", month: "short" }
            : { day: "numeric", month: "short", year: "numeric" },
        );
  return `${start} – ${full}`;
}

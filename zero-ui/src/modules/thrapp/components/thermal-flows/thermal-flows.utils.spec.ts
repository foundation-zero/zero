import { sumBy } from "lodash";
import { describe, expect, it } from "vitest";
import {
  FILTER_OPTIONS,
  FILTER_SHARE,
  MODULE_KEYS,
  NO_FILTERS,
  SANKEY_SIZE,
  SCENARIO_IDS,
  SCENARIOS,
} from "./thermal-flows.consts";
import { Scenario } from "./thermal-flows.types";
import {
  arcPath,
  foldSmallSources,
  formatDateRange,
  heatInSegments,
  heatOutSegments,
  layoutModuleSankey,
  layoutSankey,
  matchingHours,
  rangeDays,
  rangeHours,
  ringArcs,
  sliceTreemap,
  sourceRows,
  spreadLabels,
  summarise,
  timelinePaths,
  timelineWindow,
  windBand,
} from "./thermal-flows.utils";

const scenario = (flows: Scenario["flows"], electricity: Scenario["electricity"] = {}) =>
  ({ ...SCENARIOS.sailing, flows, electricity }) as Scenario;

describe("summarise", () => {
  it.each(SCENARIO_IDS)("balances heat in and out for %s", (id) => {
    const s = summarise(SCENARIOS[id]);

    // Heat lost through an asset comes out of the system, so it counts on the input side too.
    expect(s.heatIn + s.fromStorage + s.lostViaAssets).toBeCloseTo(s.heatOut + s.stored, 6);
  });

  it("derives the KPIs from the flows and the electrical input", () => {
    const s = summarise(
      scenario(
        [
          { source: "pvt", target: "pcm", kW: 8 },
          { source: "pvt", target: "loss", kW: 2 },
          { source: "heatPump", target: "dhw", kW: 6 },
          { source: "pcm", target: "freshWater", kW: 6 },
          { source: "dhw", target: "hotWater", kW: 5 },
          { source: "dhw", target: "unmeasured", kW: 1 },
          { source: "thrusters", target: "loss", kW: 2, lost: true },
        ],
        { pvt: 1, heatPump: 2 },
      ),
    );

    expect(s).toMatchObject({
      heatIn: 16,
      capture: 10,
      generation: 6,
      stored: 2,
      fromStorage: 0,
      use: 11,
      loss: 4,
      lostViaAssets: 2,
      unmeasured: 1,
      electricity: 3,
    });
    expect(s.systemCop).toBeCloseTo(16 / 3);
    expect(s.deliveredCop).toBeCloseTo(11 / 3);
    expect(s.wasteHeatUsage).toBeCloseTo(10 / 20);
    // 2 kW of the 10 kW captured goes to sea, and 2 kW leaves through the thrusters.
    expect(s.wasteHeatCapture).toBeCloseTo(8 / 12);
    expect(s.wasteHeatLost).toBe(4);
    expect(s.balanceGap).toBe(7);
  });
});

describe("sourceRows", () => {
  it("lists active sources largest first with their COP", () => {
    const rows = sourceRows(SCENARIOS.coldShore);

    expect(rows.map(({ id }) => id)).toEqual([
      "heatPump",
      "pcmElements",
      "shorePower",
      "hvac",
      "pvt",
      "dc",
    ]);
    expect(rows[0].cop).toBeCloseTo(8 / 2.7);
  });

  it("leaves out sources that only lose heat", () => {
    expect(sourceRows(SCENARIOS.lastWeek).map(({ id }) => id)).not.toContain("thrusters");
  });
});

describe("foldSmallSources", () => {
  it("folds small sources of one role into one node and keeps the totals", () => {
    const { flows, folded } = foldSmallSources(SCENARIOS.lastWeek.flows);

    expect(folded).toEqual(expect.arrayContaining(["shorePower", "thrusters", "pvt", "drives"]));
    expect(flows.some((f) => f.source === "otherCapture")).toBe(true);
    expect(sumBy(flows, "kW")).toBeCloseTo(sumBy(SCENARIOS.lastWeek.flows, "kW"));
  });

  it("leaves a lone small source as it is", () => {
    const flows = [
      { source: "pvt" as const, target: "pcm" as const, kW: 100 },
      { source: "dc" as const, target: "dhw" as const, kW: 1 },
    ];

    expect(foldSmallSources(flows)).toEqual({ flows, folded: [] });
  });
});

describe("layoutSankey", () => {
  it.each(SCENARIO_IDS)("keeps every node of %s inside the chart", (id) => {
    const { nodes } = layoutSankey(SCENARIOS[id]);

    nodes.forEach((node) => {
      expect(node.y).toBeGreaterThanOrEqual(SANKEY_SIZE.top);
      expect(node.y + node.height).toBeLessThanOrEqual(SANKEY_SIZE.height + 0.001);
    });
  });

  it("stacks a node's bands without gaps", () => {
    const { nodes, links } = layoutSankey(SCENARIOS.sailing);
    const pcm = nodes.find(({ id }) => id === "pcm")!;
    const outs = links.filter(({ source }) => source === "pcm");

    expect(sumBy(outs, "width")).toBeCloseTo((pcm.outflow / pcm.value) * pcm.height);
  });

  it("lists sources without heat as idle and marks sources that only lose heat", () => {
    const { idle, nodes } = layoutSankey(SCENARIOS.lastWeek, false);

    expect(idle).toEqual(["heatPump"]);
    expect(nodes.find(({ id }) => id === "thrusters")?.lost).toBe(true);
  });
});

describe("segments", () => {
  it("splits heat in and heat out into rings with equal totals", () => {
    const [inRoles, inAssets] = heatInSegments(SCENARIOS.coldShore);
    const [outGroups, outParts] = heatOutSegments(SCENARIOS.coldShore);

    expect(sumBy(inRoles, "kW")).toBeCloseTo(sumBy(inAssets, "kW"));
    expect(sumBy(outGroups, "kW")).toBeCloseTo(sumBy(outParts, "kW"));
    expect(inRoles.find(({ key }) => key === "fromStorage")?.kW).toBeCloseTo(4);
  });

  it("names each loss after the asset it leaves through", () => {
    const [, parts] = heatOutSegments(SCENARIOS.lastWeek);

    expect(parts.filter(({ role }) => role === "loss").map(({ label }) => label.params)).toEqual([
      { asset: "thrusters" },
      { asset: "pvt" },
      { asset: "drives" },
    ]);
  });
});

describe("arcPath", () => {
  it("draws a full ring as two halves", () => {
    expect(arcPath(10, 20, 0, 2 * Math.PI).match(/M/g)).toHaveLength(2);
  });

  it("spreads ring segments over the span", () => {
    const segment = { role: "use" as const, label: { key: "" }, nodes: [] };
    const arcs = ringArcs(
      [
        [
          { ...segment, key: "a", kW: 1 },
          { ...segment, key: "b", kW: 3 },
        ],
      ],
      0,
      Math.PI,
      [[10, 20]],
    );

    expect(arcs.map(({ key, ring }) => [key, ring])).toEqual([
      ["a", 0],
      ["b", 0],
    ]);
  });
});

describe("sliceTreemap", () => {
  it("fills the area with one column per group", () => {
    const [groups, parts] = heatOutSegments(SCENARIOS.sailing);
    const tiles = sliceTreemap(groups, parts, 600, 300);

    expect(sumBy(tiles, ({ width, height }) => width * height)).toBeCloseTo(600 * 300);
  });
});

describe("spreadLabels", () => {
  it("keeps labels apart and inside the bounds", () => {
    expect(spreadLabels([10, 12, 14, 95], 10, 0, 100)).toEqual([10, 20, 30, 95]);
    expect(spreadLabels([90, 95, 99], 10, 0, 100)).toEqual([80, 90, 100]);
  });
});

describe("timelineWindow", () => {
  it("shows the last 24 hours up to now, with the cursor at now, when live", () => {
    expect(timelineWindow("live", 13)).toEqual({
      from: -11,
      to: 13,
      dataUntil: 13,
      cursor: 13,
      ticks: [-6, 0, 6, 12].map((at) => ({ at, label: "clock" })),
    });
  });

  it("shows the whole of today with data until now", () => {
    const window = timelineWindow("today", 13);

    expect([window.from, window.to, window.dataUntil, window.cursor]).toEqual([0, 24, 13, 13]);
    expect(window.ticks.map(({ at }) => at)).toEqual([0, 6, 12, 18, 24]);
  });

  it("has no cursor for the averaged ranges and ends them at now", () => {
    const day = timelineWindow("day", 13);
    const week = timelineWindow("week", 13);

    expect(day.cursor).toBeUndefined();
    expect(day.ticks[day.ticks.length - 1]).toEqual({ at: 13, label: "now" });
    expect(week.from).toBe(13 - 168);
    expect(week.ticks.filter(({ label }) => label === "day").map(({ at }) => at)).toEqual([
      -144, -120, -96, -72, -48, -24, 0,
    ]);
  });
});

describe("timelinePaths", () => {
  it("closes the area under the last point, so a partial day stops at now", () => {
    const { line, area } = timelinePaths(
      [
        { x: 0, value: 0 },
        { x: 0.5, value: 10 },
      ],
      100,
      20,
      10,
    );

    expect(line).toBe("M0.0 20.0L50.0 0.0");
    expect(area).toBe("M0.0 20.0L50.0 0.0L50.0 20L0.0 20Z");
  });
});

describe("summarise conversion", () => {
  it("counts the heat into the chiller and the cooling it delivers", () => {
    const s = summarise(
      scenario([
        { source: "pcm", target: "adsorption", kW: 6 },
        { source: "adsorption", target: "cooling", kW: 3.6 },
        { source: "adsorption", target: "loss", kW: 2.4 },
      ]),
    );

    expect([s.conversionIn, s.conversionOut]).toEqual([6, 3.6]);
  });
});

describe("layoutModuleSankey", () => {
  const cases = SCENARIO_IDS.flatMap((id) => [
    [id, true],
    [id, false],
  ]) as [(typeof SCENARIO_IDS)[number], boolean][];

  it.each(cases)("shows every module once for %s (sources %s)", (id, sources) => {
    const { nodes } = layoutModuleSankey(SCENARIOS[id], sources);

    expect(nodes.filter((n) => n.kind === "module").map((n) => n.module)).toEqual(
      expect.arrayContaining(MODULE_KEYS),
    );
    expect(nodes.filter((n) => n.kind === "module")).toHaveLength(MODULE_KEYS.length);
  });

  it.each(cases)("balances every module for %s (sources %s)", (id, sources) => {
    const { nodes } = layoutModuleSankey(SCENARIOS[id], sources);
    const modules = nodes.filter(
      (n) => n.kind === "module" && (sources || n.role !== "capture") && n.value,
    );

    for (const node of modules) {
      expect({ [node.id]: node.inflow }).toEqual({ [node.id]: expect.closeTo(node.outflow, 6) });
    }
  });

  it.each(cases)("puts all heat in at the ends for %s (sources %s)", (id, sources) => {
    const { links } = layoutModuleSankey(SCENARIOS[id], sources);
    const starts = new Set(links.map((l) => l.source));
    const ins = links.filter((l) => !links.some((other) => other.target === l.source));
    const outs = links.filter((l) => l.target.startsWith("end:"));

    expect(starts.size).toBeGreaterThan(0);
    expect(sumBy(ins, "kW")).toBeCloseTo(sumBy(outs, "kW"), 6);
  });

  it("folds the shore power converter into the drives module", () => {
    const { links } = layoutModuleSankey(SCENARIOS.coldShore, true);

    expect(
      links.some((l) => l.source === "source:shorePower" && l.target === "module:drives"),
    ).toBe(true);
  });

  it("ends charging buffers in storage and starts discharging ones from storage", () => {
    const flows: Scenario["flows"] = [
      { source: "pvt", target: "pcm", kW: 10 },
      { source: "pcm", target: "adsorption", kW: 6 },
      { source: "adsorption", target: "cooling", kW: 6 },
      { source: "dhw", target: "hotWater", kW: 3 },
    ];
    const { links } = layoutModuleSankey(scenario(flows), false);

    expect(links).toContainEqual(
      expect.objectContaining({ source: "module:pcm", target: "end:storage", kW: 4 }),
    );
    expect(links).toContainEqual(
      expect.objectContaining({ source: "source:fromStorage", target: "module:dhw", kW: 3 }),
    );
  });

  it("joins fresh water heating and domestic hot water into one hot water end", () => {
    const { nodes } = layoutModuleSankey(SCENARIOS.sunnyAnchor, false);

    expect(nodes.filter((n) => n.kind === "end").map((n) => n.id)).toContain("end:hotWater");
    expect(nodes.find((n) => n.id === "end:hotWater")?.assets).toEqual(["freshWater", "hotWater"]);
  });

  it("sits generators just before their module, level with their band", () => {
    const { nodes, links } = layoutModuleSankey(SCENARIOS.coldShore, true);
    const generators = nodes.filter((n) => n.kind === "generator");

    expect(generators.length).toBeGreaterThan(0);
    for (const generator of generators) {
      const outflows = links.filter((l) => l.source === generator.id);
      expect(outflows).toHaveLength(1);
      const [link] = outflows;
      const module = nodes.find((n) => n.id === link.target)!;
      expect(generator.x).toBeLessThan(module.x);
      expect(generator.x).toBeGreaterThan(module.x - 200);
      expect(link.path).toMatch(new RegExp(`^M[\\d.]+ ${generator.y}C`));
    }
  });

  it("groups the generators of one module when the sources are off", () => {
    const { nodes } = layoutModuleSankey(SCENARIOS.coldShore, false);

    expect(nodes.filter((n) => n.kind === "generator").map((n) => n.id)).toEqual(
      expect.arrayContaining(["generator:dhw"]),
    );
    expect(nodes.some((n) => n.id.startsWith("source:") && n.id !== "source:fromStorage")).toBe(
      false,
    );
  });
});

describe("header filters", () => {
  it("gives each filter group shares that add up to the whole", () => {
    for (const options of Object.values(FILTER_OPTIONS)) {
      expect(sumBy(options, (option) => FILTER_SHARE[option])).toBeCloseTo(1);
    }
  });

  it("keeps every hour without filters, and the picked share with them", () => {
    expect(matchingHours(NO_FILTERS, 24)).toBe(24);
    expect(matchingHours({ ...NO_FILTERS, context: ["sailing"], wind: ["medium"] }, 168)).toBe(20);
    expect(matchingHours({ ...NO_FILTERS, context: ["sailing", "anchor"] }, 24)).toBe(17);
  });

  it("bands the wind at 10 and 21 kn", () => {
    expect([0, 10, 11, 21, 22].map(windBand)).toEqual(["low", "low", "medium", "medium", "high"]);
  });

  it("counts both ends of a range of days", () => {
    const dates = { from: new Date(2026, 11, 1), to: new Date(2026, 11, 14) };
    expect(rangeDays(dates)).toBe(14);
    expect(rangeHours("week", dates, 13)).toBe(336);
    expect(rangeHours("today", null, 13)).toBe(13);
  });

  it("names the month and year once when the ends share them", () => {
    const day = (month: number, date: number, year = 2026) => new Date(year, month, date);
    expect(formatDateRange({ from: day(11, 1), to: day(11, 14) })).toBe("1 – 14 Dec 2026");
    expect(formatDateRange({ from: day(10, 28), to: day(11, 3) })).toBe("28 Nov – 3 Dec 2026");
    expect(formatDateRange({ from: day(11, 30, 2025), to: day(0, 2) })).toBe(
      "30 Dec 2025 – 2 Jan 2026",
    );
    expect(formatDateRange({ from: day(11, 5), to: day(11, 5) })).toBe("5 Dec 2026");
  });
});

import { RegisteredTooltipContext } from "@/modules/thrapp/components/tooltip";
import { MimicComponentType } from "@/modules/thrapp/types";
import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { describe, expect, it } from "vitest";
import { isReactive, ref } from "vue";
import { type LocationQuery } from "vue-router";
import {
  findTooltipContext,
  fromTooltipQuery,
  getTooltipContext,
  getTooltipContexts,
  TOOLTIP_CONTEXTS,
  toTooltipQuery,
} from ".";
import { getField, isCustomField, isPlaceholderField } from "../providers";

const describeContext = ({ type, registerField, module }: RegisteredTooltipContext) =>
  `${type} ${registerField} (${module})`;

const YARD_TAG_KEY = /^\d+(-\d+)*$/;

describe("loading", () => {
  it("evaluates a context's tooltip getter and keeps a ref from making it reactive", () => {
    const context = getTooltipContext(MimicComponentType.HeatPump)("1035");

    expect(Object.getOwnPropertyDescriptor(context, "tooltip")?.get).toBeUndefined();
    expect(isReactive(ref(context).value)).toBe(false);
  });

  it("gives every yard-tag key its own yard tag", () => {
    const mismatches = TOOLTIP_CONTEXTS.filter(
      ({ registerField, tooltip }) =>
        YARD_TAG_KEY.test(registerField) && tooltip?.yardTag !== registerField,
    ).map(describeContext);

    expect(mismatches).toEqual([]);
  });
});

describe("lookup by type and register key", () => {
  it("finds a live component by its yard tag", () => {
    const { "1018": pump } = getTooltipContexts(MimicComponentType.Pump, ["1018"]);

    expect(pump.source).toEqual(getField(SensorComponentType.Pump, "pvt", "pvtPumpMainFwd"));
    expect(pump.controls.pump).toEqual(
      getField(ControlComponentType.Pump, "pvt", "pvtPumpMainFwd"),
    );
    expect(pump).toMatchObject({ registerField: "1018", type: MimicComponentType.Pump });
  });

  it("finds a manual component, without source and with empty records", () => {
    const { "1155": manualValve } = getTooltipContexts(MimicComponentType.ManualValve, ["1155"]);

    expect(manualValve).toMatchObject({
      source: undefined,
      sensors: {},
      controls: {},
      parameters: {},
      controllerState: {},
      custom: {},
      tooltip: { title: "Manual switch valve", yardTag: "1155" },
    });
  });

  it("finds a named component by module and name", () => {
    const circuit = getTooltipContext(MimicComponentType.ConnectingCircuit)("pvt:pcm");

    expect(describeContext(circuit)).toBe("ConnectingCircuit pvt:pcm (pvt)");
    expect(circuit.tooltip?.yardTag).toBeUndefined();
  });

  it("gives the asked module's view of a key in two modules, else the first module's", () => {
    const { "1004": dhwView } = getTooltipContexts(
      MimicComponentType.HeatExchanger,
      ["1004"],
      "dhw",
    );
    const { "1004": defaultView } = getTooltipContexts(MimicComponentType.HeatExchanger, ["1004"]);

    expect(dhwView.source).toEqual(
      getField(SensorComponentType.HeatTransferDevice, "dhw", "dhwAdsorptionExchanger"),
    );
    expect(dhwView.module).toBe("dhw");
    expect(defaultView.module).toBe("adsorption");
  });

  it("finds a component whose source is a placeholder, with its key as yard tag", () => {
    const chiller = getTooltipContext(MimicComponentType.AdsorptionChiller)("1034");

    expect(isPlaceholderField(chiller.source)).toBe(true);
    expect(chiller.tooltip?.yardTag).toBe("1034");
  });
});

describe("find by field", () => {
  it.each([
    {
      sample: "a sensor",
      field: getField(
        SensorComponentType.Temperature,
        "adsorption",
        "adsorptionTemperatureHotReturn",
      ),
      found: ["TemperatureSensor 1038-36 (adsorption)"],
    },
    {
      sample: "a module with no mimic",
      field: getField(SensorComponentType.Ugrid, "dcAcInverter", "_05_11U101"),
      found: ["PowerConverter dc:ugrid-2 (dc)"],
    },
    {
      sample: "a heat exchanger, before its exchange circuit views",
      field: getField(SensorComponentType.HeatTransferDevice, "dhw", "dhwAdsorptionExchanger"),
      found: [
        "HeatExchanger 1004 (dhw)",
        "ExchangeCircuit adsorption:domesticHotWater (adsorption)",
      ],
    },
    {
      sample: "a circuit, its own module first",
      field: getField(SensorComponentType.HeatTransferDevice, "pvt", "pvtPcmHeat"),
      found: ["ConnectingCircuit pvt:pcm (pvt)", "ConnectingCircuit pcm:pvt (pcm)"],
    },
    {
      sample: "a placeholder",
      field: getField(SensorComponentType.HeatPump, "dhw", "placeholder"),
      found: [],
    },
  ])("finds the contexts fed by $sample", ({ field, found }) => {
    expect(findTooltipContext(field).map(describeContext)).toEqual(found);
  });

  it("finds nothing for an unknown field", () => {
    expect(findTooltipContext([SensorComponentType.Pump, "pvt", "noSuchField", null])).toEqual([]);
  });

  it("never finds a custom source", () => {
    const { source } = getTooltipContext(MimicComponentType.BoilerTank)("1053");

    expect(isCustomField(source)).toBe(true);
    expect(findTooltipContext(source!)).toEqual([]);
  });
});

describe("find by yard tag", () => {
  it.each([
    { sample: "a sensor", yardTag: "1038-36", found: ["TemperatureSensor 1038-36 (adsorption)"] },
    {
      // The exchange circuits that show heat exchanger 1004's heat transfer name its yard tag too.
      sample: "a key in two modules",
      yardTag: "1004",
      found: [
        "HeatExchanger 1004 (adsorption)",
        "HeatExchanger 1004 (dhw)",
        "ExchangeCircuit adsorption:domesticHotWater (adsorption)",
        "ExchangeCircuit dhw:adsorption (dhw)",
      ],
    },
    { sample: "a named component", yardTag: "45002076", found: ["PowerConverter dc:aft-1 (dc)"] },
    { sample: "nothing", yardTag: "99999999", found: [] },
  ])("finds the contexts that name the yard tag of $sample", ({ yardTag, found }) => {
    expect(findTooltipContext(yardTag).map(describeContext)).toEqual(found);
  });
});

describe("opening from the URL", () => {
  const dhwHeatExchanger = getTooltipContext(MimicComponentType.HeatExchanger)("1004", "dhw");
  const adsorptionHeatExchanger = getTooltipContext(MimicComponentType.HeatExchanger)("1004");

  it("names the module in the query only for a context that is not the default for its key", () => {
    expect(toTooltipQuery(dhwHeatExchanger)).toEqual({
      tooltip: "1004",
      type: MimicComponentType.HeatExchanger,
      module: "dhw",
    });
    expect(toTooltipQuery(adsorptionHeatExchanger)).toEqual({
      tooltip: "1004",
      type: MimicComponentType.HeatExchanger,
      module: undefined,
    });
  });

  it("opens the context a query names", () => {
    expect(fromTooltipQuery({ tooltip: "1004", type: "HeatExchanger", module: "dhw" })).toBe(
      dhwHeatExchanger,
    );
    expect(fromTooltipQuery({ tooltip: "1004", type: "HeatExchanger" })).toBe(
      adsorptionHeatExchanger,
    );
    // A bare `?module` is parsed as null: no module, so the default context.
    expect(fromTooltipQuery({ tooltip: "1004", type: "HeatExchanger", module: null })).toBe(
      adsorptionHeatExchanger,
    );
  });

  it.each<{ case: string; query: LocationQuery }>([
    { case: "an unknown type", query: { tooltip: "1004", type: "NoSuchType" } },
    { case: "an unknown key", query: { tooltip: "9999", type: "HeatExchanger" } },
    { case: "an unknown module", query: { tooltip: "1004", type: "HeatExchanger", module: "x" } },
    {
      case: "a module without the key",
      query: { tooltip: "1004", type: "HeatExchanger", module: "pvt" },
    },
    { case: "no type", query: { tooltip: "1004" } },
    { case: "no key", query: { type: "HeatExchanger" } },
    { case: "a repeated key", query: { tooltip: ["1004", "1003"], type: "HeatExchanger" } },
    {
      case: "a repeated module",
      query: { tooltip: "1004", type: "HeatExchanger", module: ["dhw", "adsorption"] },
    },
  ])("opens nothing for a query with $case", ({ query }) => {
    expect(fromTooltipQuery(query)).toBeUndefined();
  });
});

describe("errors", () => {
  it("rejects a key the type does not have, at compile time", () => {
    // @ts-expect-error: there is no heat exchanger 9999.
    expect(() => getTooltipContext(MimicComponentType.HeatExchanger)("9999")).toThrow(
      "No HeatExchanger 9999 in the mimic data",
    );
  });

  it("rejects a key the module does not have for the type, at compile time", () => {
    expect(() =>
      // @ts-expect-error: the pvt mimic data has no heat exchanger 1004.
      getTooltipContexts(MimicComponentType.HeatExchanger, ["1004"], "pvt"),
    ).toThrow("No HeatExchanger 1004 in the pvt mimic data");
  });
});

import { describe, expect, it } from "vitest";
import {
  bounds,
  fieldBounds,
  parameterKind,
  resolve,
  Schema,
  simulationInputs,
  Spec,
} from "./generate-mqtt-graphql-queries.ts";

describe("parameterKind", () => {
  it.each([
    [{ type: "boolean" }, "Enabled"],
    [{ type: "array" }, "Tuning"],
    [{ type: "number", "x-quantity": "temperature" }, "Temperature"],
    [{ type: "number", "x-quantity": "dutypoint" }, "Dutypoint"],
    [{ type: "number", "x-quantity": "flow_ratio" }, "FlowRatio"],
    [{ type: "number", "x-quantity": "valve_position" }, "FlowControl"],
  ])("reads %o as %s", (schema, kind) => {
    expect(parameterKind("dhw", "parameter", schema)).toBe(kind);
  });

  it("fails on a number without a quantity", () => {
    expect(() => parameterKind("dhw", "newSetpoint", { type: "number" })).toThrow(
      "Parameter dhw.newSetpoint has no kind: its x-quantity in the thrs-control Spec is undefined",
    );
  });

  it("fails on a quantity thrapp has no kind for", () => {
    expect(() =>
      parameterKind("dhw", "newSetpoint", { type: "number", "x-quantity": "pressure" }),
    ).toThrow(
      'Parameter dhw.newSetpoint has no kind: its x-quantity in the thrs-control Spec is "pressure"',
    );
  });
});

describe("resolve", () => {
  const spec: Spec = {
    channels: {},
    components: {
      schemas: {
        Ratio: { type: "number", "x-quantity": "ratio" },
        Dutypoint: { $ref: "#/components/schemas/Ratio", "x-quantity": "dutypoint" },
      },
    },
  };

  it("keeps the quantity of a type built on another", () => {
    expect(resolve(spec, { $ref: "#/components/schemas/Dutypoint" })).toEqual({
      type: "number",
      "x-quantity": "dutypoint",
    });
  });
});

describe("bounds", () => {
  const spec: Spec = {
    channels: {},
    components: {
      schemas: {
        Celsius: { type: "number", minimum: -273.15, "x-quantity": "temperature" },
        Ratio: { type: "number", minimum: 0, maximum: 1, "x-quantity": "ratio" },
        Dutypoint: { $ref: "#/components/schemas/Ratio", minimum: 0.1 },
        Cooldown: { type: "number", exclusiveMinimum: 0, maximum: 20 },
        Stamped_Dutypoint_: {
          type: "object",
          properties: { Value: { $ref: "#/components/schemas/Dutypoint" } },
        },
        Stamped_OnOff_: { type: "object", properties: { Value: { type: "boolean" } } },
      },
    },
  };
  const boundsOf = (schema: Schema) => bounds(resolve(spec, schema)!);

  it("takes a bound of a type built on another over its base's", () => {
    expect(boundsOf({ $ref: "#/components/schemas/Dutypoint" })).toEqual({
      minimum: 0.1,
      maximum: 1,
    });
  });

  it("takes a bound set beside a reference over the referenced type's", () => {
    expect(boundsOf({ $ref: "#/components/schemas/Celsius", minimum: 40, maximum: 65 })).toEqual({
      minimum: 40,
      maximum: 65,
    });
  });

  it("keeps exclusive bounds", () => {
    expect(boundsOf({ $ref: "#/components/schemas/Cooldown" })).toEqual({
      exclusiveMinimum: 0,
      maximum: 20,
    });
  });

  it("is nothing for a number without bounds", () => {
    expect(boundsOf({ type: "number" })).toBeUndefined();
  });

  it("gives an actuator's stamped fields their value's bounds, by GraphQL name", () => {
    const pump: Schema = {
      type: "object",
      properties: {
        Dutypoint: { $ref: "#/components/schemas/Stamped_Dutypoint_" },
        On: { $ref: "#/components/schemas/Stamped_OnOff_" },
      },
    };

    expect(fieldBounds(spec, pump)).toEqual({ dutypoint: { minimum: 0.1, maximum: 1 } });
  });
});

describe("simulationInputs", () => {
  const spec = (properties: Record<string, Schema>): Spec => ({
    channels: {
      inputs: {
        address: "thrs/simulator/simulation-inputs",
        messages: { message: { payload: { $ref: "#/components/schemas/SimulationInputs" } } },
      },
    },
    components: {
      schemas: {
        SimulationInputs: { type: "object", properties },
        Boundary: { title: "Boundary", type: "object" },
        Pcs: { title: "Pcs", type: "object" },
        FlowSensor: { title: "FlowSensor", type: "object" },
      },
    },
  });

  it("gives each input its API name and thrsim type, sorted by name", () => {
    expect(
      simulationInputs(
        spec({
          ThrustersPcs: { $ref: "#/components/schemas/Pcs" },
          DhwDcSupply: { $ref: "#/components/schemas/Boundary" },
        }),
      ),
    ).toEqual([
      ["dhwDcSupply", "Boundary"],
      ["thrustersPcs", "Pcs"],
    ]);
  });

  it("leaves out the inputs the simulator derives", () => {
    expect(
      simulationInputs(
        spec({ DcFlowRecovery: { $ref: "#/components/schemas/FlowSensor", readOnly: true } }),
      ),
    ).toEqual([]);
  });

  it("fails on an input thrsim has no type for", () => {
    expect(() =>
      simulationInputs(spec({ DhwNewInput: { $ref: "#/components/schemas/FlowSensor" } })),
    ).toThrow("Simulation input DhwNewInput has no thrsim type: its schema is FlowSensor");
  });
});

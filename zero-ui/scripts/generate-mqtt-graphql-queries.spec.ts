import { describe, expect, it } from "vitest";
import {
  inclusiveBounds,
  parameterKind,
  resolve,
  Schema,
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

describe("inclusiveBounds", () => {
  const spec: Spec = {
    channels: {},
    components: {
      schemas: {
        Celsius: { type: "number", minimum: -273.15, "x-quantity": "temperature" },
        Ratio: { type: "number", "x-quantity": "ratio" },
        Dutypoint: { $ref: "#/components/schemas/Ratio", minimum: 0.1 },
        Cooldown: { type: "number", exclusiveMinimum: 0 },
      },
    },
  };
  const bounds = (schema: Schema) => inclusiveBounds(resolve(spec, schema)!);

  it("takes the bound of a type built on another", () => {
    expect(bounds({ $ref: "#/components/schemas/Dutypoint" })).toEqual({
      minimum: 0.1,
      maximum: undefined,
    });
  });

  it("takes a bound set beside a reference over the referenced type's", () => {
    expect(bounds({ $ref: "#/components/schemas/Celsius", minimum: 40, maximum: 65 })).toEqual({
      minimum: 40,
      maximum: 65,
    });
  });

  it("leaves out exclusive bounds", () => {
    expect(bounds({ $ref: "#/components/schemas/Cooldown" })).toEqual({
      minimum: undefined,
      maximum: undefined,
    });
  });
});

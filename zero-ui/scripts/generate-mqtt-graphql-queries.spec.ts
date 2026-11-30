import { describe, expect, it } from "vitest";
import { parameterKind } from "./generate-mqtt-graphql-queries.ts";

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

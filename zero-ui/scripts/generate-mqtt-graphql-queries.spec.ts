import { buildSchema, GraphQLEnumType } from "graphql";
import { describe, expect, it } from "vitest";
import {
  bounds,
  controllersByComponent,
  enumMemberName,
  enumsUnder,
  fieldBounds,
  linkKey,
  linkPaths,
  parameterKind,
  renderEnum,
  resolve,
  Schema,
  Spec,
} from "./generate-mqtt-graphql-queries.ts";

describe("enumsUnder", () => {
  const schema = buildSchema(`
    type Query { marpower: Marpower, thrs: Thrs, alerts: Alerts }
    type Marpower { mode: AmcsMode, pumps: [Pump] }
    type Pump { controlMode: PumpControlMode }
    type Thrs { mode: AmcsMode, status: Status! }
    type Alerts { priority: Priority }
    enum AmcsMode { LOCAL AUTO }
    enum PumpControlMode { CONSTANT_SPEED }
    enum Status { IDLE }
    enum Priority { ALARM }
  `);

  it("finds each enum under the roots once, by name", () => {
    expect(enumsUnder(schema, ["marpower", "thrs"]).map(({ name }) => name)).toEqual([
      "AmcsMode",
      "PumpControlMode",
      "Status",
    ]);
  });

  it("fails on a root the API does not have", () => {
    expect(() => enumsUnder(schema, ["termodinamica"])).toThrow(
      "The MQTT GraphQL API has no root field termodinamica",
    );
  });
});

describe("enumMemberName", () => {
  it.each([
    ["IDLE", "Idle"],
    ["BOOSTING_HEATPUMP", "BoostingHeatpump"],
    ["_1_ST", "_1St"],
  ])("names %s %s", (value, member) => {
    expect(enumMemberName(value)).toBe(member);
  });
});

describe("renderEnum", () => {
  it("keeps the values the API serves", () => {
    const type = new GraphQLEnumType({
      name: "ThrsControlDhwBoostingModeName",
      values: { IDLE: {}, BOOSTING_HEATPUMP: {} },
    });
    expect(renderEnum(type)).toBe(
      [
        "export enum ThrsControlDhwBoostingModeName {",
        '  Idle = "IDLE",',
        '  BoostingHeatpump = "BOOSTING_HEATPUMP",',
        "}",
      ].join("\n"),
    );
  });

  it("fails on two values with one member name", () => {
    const type = new GraphQLEnumType({ name: "Mode", values: { A_B: {}, A__B: {} } });
    expect(() => renderEnum(type)).toThrow("Mode has two values named AB in TypeScript");
  });
});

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

describe("linkPaths", () => {
  it.each([
    ["drives_pump1.dutypoint", ["drives_pump1.dutypoint"]],
    [
      ["a", "b"],
      ["a", "b"],
    ],
    [{ sum: ["a.flow", "b.flow"] }, ["a.flow", "b.flow"]],
    [{ controller: "valve.setpoint" }, ["valve.setpoint"]],
    [{ ratio: "ratio_setpoint" }, ["ratio_setpoint"]],
    [{ computed: "the sum of its branches' flows" }, []],
    [["minimum_setpoint", 1], ["minimum_setpoint"]],
  ])("reads %o as %o", (value, paths) => {
    expect(linkPaths(value)).toEqual(paths);
  });
});

describe("linkKey", () => {
  it.each([
    ["drives_pump1.dutypoint", "drivesPump1"],
    ["drives_temperature_supply.temperature", "drivesTemperatureSupply"],
    ["shorepower_flow_setpoint", "shorepowerFlowSetpoint"],
  ])("reads %s as %s", (path, key) => {
    expect(linkKey(path)).toBe(key);
  });
});

describe("controllersByComponent", () => {
  const part = () => [];
  const controller = (key: string, actuators: string[], measurements: string[]) => ({
    key,
    componentType: "ControllerStateComponentType.PIDController",
    path: [],
    links: { actuators, measurements, targets: [] },
  });

  it("lists each controller under what it drives and what it measures", () => {
    const modules = {
      drives: {
        definitions: {
          sensorValues: part(),
          controlValues: part(),
          parameters: part(),
          controllerState: [
            controller("shorepower", ["pump1", "pump2"], ["flowShorepower"]),
            controller("propulsion", ["pump1", "pump2"], []),
          ],
        },
        selections: { sensorValues: [], controlValues: [], parameters: [], controllerState: [] },
      },
    };
    expect(controllersByComponent(modules)).toEqual({
      "drives:flowShorepower": ["shorepower"],
      "drives:pump1": ["propulsion", "shorepower"],
      "drives:pump2": ["propulsion", "shorepower"],
    });
  });
});

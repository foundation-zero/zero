#!/usr/bin/env node

/**
 * Generates thrapp's component definitions and its query fragments for the MQTT GraphQL API
 * (zero-mqtt-graphql) from the AsyncAPI Specs that API serves.
 *
 * A component is identified by its technical name, the last segment of its topic: the same
 * name in the IO list, the marpower Spec and thrs-control. A module shows the devices zero-data
 * puts in it (THRS, fresh water, seawater, propulsion drives, converters, …), the values
 * thrs-control computes for it (`thrs/controller/<module>/…`), and the actuators and parameters
 * thrs-control takes for it. Until the sea water flow meter publishes its temperature, the
 * seawater module also gets the A+T processor's water temperature from the A+T Spec (ZERO-2922).
 * The dhw module also gets the heat pump's own readings from the Termodinamica Spec.
 *
 * Each query fragment selects a module part, each component where the API answers it, and each
 * definition carries that path, so thrapp finds its components in the response. Aliases rename
 * raw AMCS leaves and `timeStamp` to what thrapp calls them.
 *
 * The enums come from the GraphQL schema the API serves for the Specs, committed next to them, so
 * their values are the ones it serves.
 *
 * It first regenerates the Specs and that schema (commit them too) unless `--skip-specs` is given.
 *
 * Usage: pnpm generate-mqtt-graphql-queries [--skip-specs]
 */

import {
  buildSchema,
  getNamedType,
  GraphQLEnumType,
  GraphQLNamedType,
  GraphQLSchema,
  isEnumType,
  isObjectType,
} from "graphql";
// lodash is CommonJS: Node gives it no named exports, unlike Vite in the app.
import lodash from "lodash";
import { execSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import * as Thrs from "../src/modules/thrapp/types/thrs.ts";

const ZERO_UI = path.resolve(import.meta.dirname, "..");
const REPO = path.resolve(ZERO_UI, "..");
const SPECS = path.join(REPO, "specs");
/** The GraphQL schema the API serves for the Specs (`just zero-mqtt-graphql/generate_schema`). */
const SCHEMA = path.join(SPECS, "schema.graphql");
const DEFINITIONS_OUTPUT = path.join(ZERO_UI, "src/modules/thrapp/lib/definitions.generated.ts");
const QUERIES_OUTPUT = path.join(
  ZERO_UI,
  "src/modules/thrapp/lib/mqtt-graphql-queries.generated.ts",
);
const ENUMS_OUTPUT = path.join(ZERO_UI, "src/modules/thrapp/lib/mqtt-graphql-enums.generated.ts");

const DEVICE_PREFIX = "marpower/";
const CONTROLLER_PREFIX = "thrs/controller/";
/** zero-data's system of THRS's own modules, which keep their bare names. */
const THRS_SYSTEM = "thrs";

/**
 * The devices thrapp shows, by zero-data's system and module (`true`: every module). THRS's own,
 * the fresh water and seawater sensors its circuits connect to, and the drives and converters it
 * cools (a battery pack is a Brightloop's converter).
 */
const SHOWN: Record<string, true | string[]> = {
  [THRS_SYSTEM]: true,
  fresh_water: ["hot"],
  sea_water: ["cold"],
  propulsion: ["drive"],
  dc_700v: ["shore-converter"],
  dc_ac: ["inverter"],
  battery: ["pack"],
};

const isShown = (channelKey: string): boolean => {
  const [system, module] = channelKey.split(".");
  const modules = SHOWN[system];
  return modules === true || (modules?.includes(module) ?? false);
};

type Part = "sensorValues" | "controlValues" | "parameters" | "controllerState";

/** thrapp's component type for a Spec's `component_type`, per part. */
const SENSOR_TYPES: Record<string, keyof typeof Thrs.SensorComponentType> = {
  pump: "Pump",
  valve: "Valve",
  temperature: "Temperature",
  flow: "Flow",
  flow_only: "FlowOnly",
  pressure: "Pressure",
  level_sensor: "Level",
  level_switch: "LevelSwitch",
  pyranometer: "Pyranometer",
  amcs_mode: "AmcsMode",
  heat_transfer: "HeatTransferDevice",
  calculated_flow: "CalculatedFlow",
  calculated_temperature: "CalculatedTemperature",
  brightloop: "Brightloop",
  battery_pack: "BrightloopConverter",
  brightloop_group: "BrightloopGroup",
  ugrid_group: "UgridGroup",
  shore_power_group: "ShorePowerGroup",
  drive: "PropulsionDrive",
  shore_converter: "ShorePowerConverter",
  converter: "Ugrid",
  pcm: "HeatTransferDevice",
};

const CONTROLLER_STATE_TYPES: Record<string, keyof typeof Thrs.ControllerStateComponentType> = {
  pid_controller: "PIDController",
  tank_controller: "DhwTanksController",
  pcm_charge_controller: "PcmChargeController",
};

const CONTROL_TYPES: Record<string, keyof typeof Thrs.ControlComponentType> = {
  pump: "Pump",
  valve: "Valve",
  heatpump: "Heatpump",
  pcm: "Pcm",
  adsorption_chiller: "AdsorptionChiller",
};

// The fields thrapp reads per component type, as thrs-api named them.

const CONTROL_FIELDS: Record<string, string[]> = {
  Pump: ["dutypoint", "on"],
  Valve: ["setpoint"],
  Pcm: ["on"],
  Heatpump: ["temperatureSetpoint", "on"],
  AdsorptionChiller: ["enable"],
};

const CONTROLLER_STATE_FIELDS: Record<string, string[]> = {
  PIDController: ["target", "measurement", "output", "error", "enabled", "tuning", "components"],
  DhwTanksController: ["tank1State", "tank2State", "tank3State", "timeToFill", "timeToHot"],
  PcmChargeController: ["charge", "energy", "chargingState", "chargeStatus"],
};

const SENSOR_FIELDS: Record<string, string[]> = {
  Temperature: ["temperature"],
  CalculatedTemperature: ["temperature"],
  Pressure: ["pressure"],
  Flow: ["flow", "temperature", "quantity"],
  FlowOnly: ["flow"],
  Pump: [
    "flow",
    "speed",
    "opTime",
    "pressure",
    "energyConsumption",
    "powerInput",
    "anyFailureActive",
    "anyWarningActive",
    "feedbackFailure",
    "externalOutOfRange",
  ],
  Valve: [
    "positionRel",
    "positionAbs",
    "anyFailureActive",
    "anyWarningActive",
    "feedbackFailure",
    "externalOutOfRange",
  ],
  Level: ["level"],
  LevelSwitch: ["empty"],
  HeatTransferDevice: ["temperatureSupply", "temperatureReturn", "flow", "heat", "deltaT"],
  CalculatedFlow: ["flow"],
  Brightloop: ["active", "maxChannelTemperature", "power"],
  BrightloopConverter: [
    "active",
    "cell01Temperature1",
    "cell01Temperature2",
    "cell02Temperature1",
    "cell02Temperature2",
    "power",
  ],
  BrightloopGroup: ["anyActive", "maxChannelTemperature", "totalPower"],
  UgridGroup: ["anyActive", "maxTempPowerStage", "totalPower"],
  ShorePowerGroup: [
    "anyActive",
    "maxEsiTransformerTemperature",
    "minEsiIgbtMinTemperature",
    "maxEsiIgbtMaxTemperature",
    "totalPower",
  ],
  PropulsionDrive: ["active", "tempPowerStage", "power"],
  ShorePowerConverter: [
    "active",
    "esiTransformerTemperature",
    "esiIgbtMinTemperature",
    "esiIgbtMaxTemperature",
    "power",
  ],
  Ugrid: ["active", "tempPowerStage", "power"],
  Pyranometer: ["irradiance"],
  AmcsMode: ["mode"],
  HeatPump: [
    "temperature",
    "compressorPower",
    "compressorCurrent",
    "compressorSpeed",
    "waterPumpSpeed",
    "systemDisabled",
    "status",
    "activeError",
  ],
};

/** The parts whose components have fields; a parameter is a field itself. */
type ComponentPart = Exclude<Part, "parameters">;

const FIELDS_BY_PART: Record<ComponentPart, Record<string, string[]>> = {
  sensorValues: SENSOR_FIELDS,
  controlValues: CONTROL_FIELDS,
  controllerState: CONTROLLER_STATE_FIELDS,
};

/** Stamped leaves whose source (measured or estimated) thrapp shows. */
const WITH_SOURCE: Record<string, string[]> = {
  HeatTransferDevice: ["temperatureSupply", "temperatureReturn", "flow"],
};

/** The payload keys of the sensor leaves a device names differently from thrapp, per type. */
const SENSOR_KEYS: Record<string, Record<string, string>> = {
  PropulsionDrive: { active: "VpEnable" },
  ShorePowerConverter: { active: "Online", power: "EsiAcBusActivePower3Phase" },
  Ugrid: { active: "Running", power: "PvPower" },
  BrightloopConverter: { active: "Running", power: "PvPower" },
};

// ============================================================================
// Names
// ============================================================================

/**
 * A topic segment or schema key as the MQTT GraphQL API names it (zero-mqtt-graphql's
 * `sanitize_to_graphql_name`): camelCase, digit groups kept apart by `_` (`string-1-2` →
 * `string1_2`), and a leading `_` before a digit.
 */
const graphqlName = (raw: string): string => {
  const words = raw
    .split(/[^A-Za-z0-9]+/)
    .flatMap((chunk) =>
      chunk
        .replace(/([a-z])([A-Z])/g, "$1 $2")
        .replace(/([A-Z])([A-Z][a-z])/g, "$1 $2")
        .replace(/([0-9])([A-Za-z])/g, "$1 $2")
        .split(" "),
    )
    .filter((word) => word.length > 0);
  const name = words.reduce((acc, word, index) => {
    const cased = index === 0 ? word.toLowerCase() : capitalize(word.toLowerCase());
    const separator = /[0-9]$/.test(acc) && /^[0-9]/.test(cased) ? "_" : "";
    return `${acc}${separator}${cased}`;
  }, "");
  return /^[0-9]/.test(name) ? `_${name}` : name;
};

/** `name` with its first letter in upper case (`freshWaterHot` → `FreshWaterHot`). */
const capitalize = (name: string): string => `${name.charAt(0).toUpperCase()}${name.slice(1)}`;

/** `freshWaterHot` → `FRESH_WATER_HOT`. */
const screamingSnakeCase = (name: string): string =>
  name.replace(/[A-Z]/g, (letter) => `_${letter}`).toUpperCase();

/** A name without case or separators, so names match across the Specs. */
const normalize = (name: string): string => name.toLowerCase().replace(/[^a-z0-9]/g, "");

/** An AMCS leaf name without its two-letter group prefix (`TF_AnyFailureActive` → `AnyFailureActive`). */
const unprefixed = (name: string): string => name.replace(/^[A-Z]{2}_/, "");

/**
 * The technical name of a topic: its last segment. The AMCS mode is the exception, published as
 * `<module>/mode` with the technical name `<module>-mode` (zero-data's `managed_topics.py`).
 */
const technicalName = (address: string): string => {
  const segments = address.split("/");
  return segments.at(-1) === "mode" ? `${segments.at(-2)}-mode` : segments.at(-1)!;
};

/** thrapp's valve type for marpower's `x-zero-valve-type` and thrs-control's `valve_type`. */
const VALVE_TYPES: Record<string, keyof typeof Thrs.ValveType> = {
  mix: "Mix",
  switch: "Switch",
  flowcontrol: "FlowControl",
};

const valveType = (type: unknown): keyof typeof Thrs.ValveType =>
  VALVE_TYPES[String(type)] ?? "Unknown";

// ============================================================================
// AsyncAPI
// ============================================================================

export interface Schema {
  $ref?: string;
  type?: string | string[];
  description?: string;
  properties?: Record<string, Schema>;
  anyOf?: Schema[];
  oneOf?: Schema[];
  [key: string]: unknown;
}

interface Channel {
  address: string;
  messages?: Record<string, Message>;
  "x-zero-component-type"?: string;
  "x-zero-yard-tag"?: string;
  "x-zero-valve-type"?: string;
  /** A controller's Links: paths into its module's values and parameters, by role. */
  "x-zero-links"?: Record<string, unknown>;
}

interface Message {
  $ref?: string;
  payload?: Schema;
}

export interface Spec {
  channels: Record<string, Channel>;
  components: { schemas: Record<string, Schema>; messages?: Record<string, Message> };
}

const readSpec = (file: string): Spec =>
  JSON.parse(fs.readFileSync(path.join(SPECS, file), "utf8"));

/** `schema` with local `$ref`s followed, and a nullable union reduced to its object arm. */
export const resolve = (spec: Spec, schema: Schema | undefined): Schema | undefined => {
  if (!schema) return undefined;
  if (schema.$ref) {
    const { $ref, ...keywords } = schema;
    const target = resolve(spec, spec.components.schemas[$ref.split("/").at(-1)!]);
    return target && { ...target, ...keywords };
  }
  const arms = schema.anyOf ?? schema.oneOf;
  if (arms && !schema.properties) {
    return arms.map((arm) => resolve(spec, arm)).find((arm) => arm?.properties) ?? schema;
  }
  return schema;
};

/** A channel's payload schema; its message may be inline or a `$ref` to a component message. */
const payload = (spec: Spec, channel: Channel): Schema | undefined => {
  const message = Object.values(channel.messages ?? {})[0];
  const resolved = message?.$ref
    ? spec.components.messages?.[message.$ref.split("/").at(-1)!]
    : message;
  return resolve(spec, resolved?.payload);
};

// ============================================================================
// Selections
// ============================================================================

interface Selection {
  /** The response name thrapp reads, and the API field it aliases when they differ. */
  name: string;
  field: string;
  children: Selection[];
}

/** A selection at a path of the API's tree, such as `["marpower", "_500000Thrs", "dhw"]`. */
interface PathSelection {
  path: string[];
  selection: Selection;
}

/** The leaves of a stamped value as thrapp reads them: `timeStamp` becomes `timestamp`. */
const stampedLeaves = (schema: Schema, withSource: boolean): Selection[] =>
  Object.keys(schema.properties ?? {})
    .map(graphqlName)
    .filter(
      (field) => field === "value" || field === "timeStamp" || (withSource && field === "source"),
    )
    .map((field) => ({ name: field === "timeStamp" ? "timestamp" : field, field, children: [] }));

/** The payload key holding thrapp's `leaf` of a component of `typeName`, if any. */
const payloadKey = (keys: string[], leaf: string, typeName: string): string | undefined => {
  const named = SENSOR_KEYS[typeName]?.[leaf];
  if (named) return keys.find((key) => key === named);
  return (
    keys.find((key) => normalize(key) === normalize(leaf)) ??
    keys.find((key) => normalize(unprefixed(key)) === normalize(leaf))
  );
};

// ============================================================================
// Generation
// ============================================================================

interface Component {
  key: string;
  module: string;
  topic: string;
  /** The Spec of the component's channel, which its payload's `$ref`s point into. */
  spec: Spec;
  path: string[];
  payload: Schema | undefined;
  componentType: string;
  yardTag?: string;
  valveType?: string;
  links?: Record<string, unknown>;
}

/** One entry of a generated definition. */
interface DefinitionEntry {
  key: string;
  /** thrapp's type, as `<Enum>.<Member>`. */
  componentType: string;
  /** Where the API answers the component, such as `["marpower", "_500000Thrs", "dhw", "dhwPump"]`. */
  path: string[];
  yardTag?: string;
  valveType?: string;
  description?: string;
  /** A parameter's default, as the Spec gives it. */
  default?: unknown;
  /** A parameter's bounds, as the Spec gives them. */
  bounds?: Thrs.Bounds;
  /** The bounds of an actuator's fields that have any, by field. */
  fieldBounds?: Record<string, Thrs.Bounds>;
  /** Its values are plain, stamped once by the message's `timestamp`. */
  stampedOnce?: true;
  /** A PID controller's Links, resolved to keys of its module's definitions. */
  links?: Thrs.ControllerLinks;
  /** A PID controller's Links as the Spec gives them, until they are resolved. */
  specLinks?: Record<string, unknown>;
}

interface ModuleOutput {
  definitions: Record<Part, DefinitionEntry[]>;
  selections: Record<Part, PathSelection[]>;
}

const emptyParts = <T>(make: () => T): Record<Part, T> => ({
  sensorValues: make(),
  controlValues: make(),
  parameters: make(),
  controllerState: make(),
});

/**
 * The components of a Spec's channels under `prefix` that `include` keeps, with the module
 * `moduleOf` gives a channel's key and address. A channel without a component type, such as a
 * subscribe-only one, is no component.
 */
const components = (
  spec: Spec,
  prefix: string,
  moduleOf: (key: string, address: string) => string,
  include: (key: string) => boolean = () => true,
): Component[] =>
  Object.entries(spec.channels).flatMap(([channelKey, channel]) => {
    const componentType = channel["x-zero-component-type"];
    const { address } = channel;
    if (!componentType || !address.startsWith(prefix) || !include(channelKey)) return [];
    return [
      {
        key: graphqlName(technicalName(address)),
        module: moduleOf(channelKey, address),
        topic: address,
        spec,
        path: address.split("/").map(graphqlName),
        payload: payload(spec, channel),
        componentType,
        yardTag: channel["x-zero-yard-tag"],
        valveType: channel["x-zero-valve-type"],
        links: channel["x-zero-links"],
      },
    ];
  });

/**
 * A device's module, from zero-data's channel key `<system>.<module>.<technical-name>`. Module
 * names repeat across systems (`cold`), so other systems' modules get the system as a prefix
 * (`freshWaterCold`); THRS's own keep their bare names.
 */
const deviceModule = (key: string): string => {
  const [system, module] = key.split(".");
  return system === THRS_SYSTEM ? module : graphqlName(`${system}_${module}`);
};

/** A computed value's module, from its address `thrs/controller/<module>/…`. */
const controllerModule = (_: string, address: string): string =>
  address.slice(CONTROLLER_PREFIX.length).split("/")[0];

/**
 * The A+T processor's water temperature, which thrapp shows as the seawater temperature until the
 * sea water flow meter publishes its own (ZERO-2922). The A+T Spec has no component types and
 * publishes the value per processor, so this component is made by hand: a temperature sensor in
 * the seawater module, its `temperature` the value of processor 0.
 */
const ATPX_WATER_TEMPERATURE = "atpx/processed/water_temp_degc/atprocessor_0";
const ATPX_WATER_TEMPERATURE_MODULE = "seaWaterCold";

/** Adds the A+T water temperature to its module and gives its key and topic. */
const addAtpxWaterTemperature = (
  atpx: Spec,
  modules: Record<string, ModuleOutput>,
): [string, string] => {
  if (!Object.values(atpx.channels).some(({ address }) => address === ATPX_WATER_TEMPERATURE)) {
    throw new Error(`The A+T Spec has no channel ${ATPX_WATER_TEMPERATURE}`);
  }
  const output = modules[ATPX_WATER_TEMPERATURE_MODULE];
  if (!output) {
    throw new Error(`The Specs have no module ${ATPX_WATER_TEMPERATURE_MODULE}`);
  }
  const segments = ATPX_WATER_TEMPERATURE.split("/").map(graphqlName);
  const processor = segments.at(-1)!;
  const path = segments.slice(0, -1);
  const key = path.at(-1)!;
  output.definitions.sensorValues.push({
    key,
    componentType: "SensorComponentType.Temperature",
    path,
  });
  output.selections.sensorValues.push({
    path: path.slice(0, -1),
    selection: {
      name: key,
      field: key,
      children: [
        {
          name: "temperature",
          field: processor,
          children: [
            { name: "value", field: "value", children: [] },
            { name: "timestamp", field: "timestamp", children: [] },
          ],
        },
      ],
    },
  });
  return [key, ATPX_WATER_TEMPERATURE];
};

/**
 * The DHW heat pump's own readings, from zero-termodinamica's bridge. The Termodinamica Spec has
 * no component types, so this component is made by hand: a heat pump in the dhw module. Its values
 * are plain, stamped once for the whole message.
 */
const TERMODINAMICA_HEAT_PUMP = "termodinamica/heat-pump";
const TERMODINAMICA_HEAT_PUMP_MODULE = "dhw";
const TERMODINAMICA_HEAT_PUMP_YARD_TAG = "50001035";
const TERMODINAMICA_TIMESTAMP = "TimeStamp";

/** Adds the Termodinamica heat pump to its module and gives its key and topic. */
const addTermodinamicaHeatPump = (
  termodinamica: Spec,
  sources: Sources,
  modules: Record<string, ModuleOutput>,
  leftOut: string[],
): [string, string] => {
  const channel = Object.values(termodinamica.channels).find(
    ({ address }) => address === TERMODINAMICA_HEAT_PUMP,
  );
  if (!channel) {
    throw new Error(`The Termodinamica Spec has no channel ${TERMODINAMICA_HEAT_PUMP}`);
  }
  const heatPumpPayload = payload(termodinamica, channel);
  if (!heatPumpPayload?.properties?.[TERMODINAMICA_TIMESTAMP]) {
    throw new Error(`${TERMODINAMICA_HEAT_PUMP} has no ${TERMODINAMICA_TIMESTAMP}`);
  }
  const output = modules[TERMODINAMICA_HEAT_PUMP_MODULE];
  if (!output) {
    throw new Error(`The Specs have no module ${TERMODINAMICA_HEAT_PUMP_MODULE}`);
  }
  const path = TERMODINAMICA_HEAT_PUMP.split("/").map(graphqlName);
  const key = path.at(-1)!;
  const component: Component = {
    key,
    module: TERMODINAMICA_HEAT_PUMP_MODULE,
    topic: TERMODINAMICA_HEAT_PUMP,
    spec: termodinamica,
    path,
    payload: heatPumpPayload,
    componentType: "heat_pump",
  };
  const context: ModuleContext = {
    module: TERMODINAMICA_HEAT_PUMP_MODULE,
    sources,
    output,
    leftOut,
  };
  const fields = selectFields(context, component, "sensorValues", "HeatPump");
  output.definitions.sensorValues.push({
    key,
    componentType: "SensorComponentType.HeatPump",
    path,
    yardTag: TERMODINAMICA_HEAT_PUMP_YARD_TAG,
    stampedOnce: true,
  });
  output.selections.sensorValues.push({
    path: path.slice(0, -1),
    selection: {
      name: key,
      field: key,
      children: [
        ...fields,
        { name: "timestamp", field: graphqlName(TERMODINAMICA_TIMESTAMP), children: [] },
      ],
    },
  });
  return [key, TERMODINAMICA_HEAT_PUMP];
};

/** The components of both Specs, as one generation reads them. */
interface Sources {
  thrsControl: Spec;
  /** The devices thrapp shows and the values thrs-control computes. */
  components: Component[];
}

/** What one module's generation reads and writes. */
interface ModuleContext {
  module: string;
  sources: Sources;
  output: ModuleOutput;
  /** What thrapp would show but the Specs give no type, field or topic for, with the reason. */
  leftOut: string[];
}

/** The selections of the fields thrapp reads from `component`; missing ones are left out. */
const selectFields = (
  context: ModuleContext,
  component: Component,
  part: ComponentPart,
  typeName: string,
): Selection[] => {
  const properties = component.payload?.properties ?? {};
  return (FIELDS_BY_PART[part][typeName] ?? []).flatMap((leaf): Selection[] => {
    const key = payloadKey(Object.keys(properties), leaf, typeName);
    if (!key) {
      context.leftOut.push(`${context.module}.${part}.${component.key}.${leaf} (no field)`);
      return [];
    }
    const leafSchema = resolve(component.spec, properties[key]);
    const withSource = WITH_SOURCE[typeName]?.includes(leaf) ?? false;
    return [
      {
        name: leaf,
        field: graphqlName(key),
        children: leafSchema?.properties ? stampedLeaves(leafSchema, withSource) : [],
      },
    ];
  });
};

/**
 * Adds `component` to a part of the module, at its path. An object field needs a selection, so a
 * component thrapp reads no fields of is left out.
 */
const addComponent = (
  context: ModuleContext,
  part: ComponentPart,
  component: Component,
  entry: Omit<DefinitionEntry, "path">,
  typeName: string,
): void => {
  const children = selectFields(context, component, part, typeName);
  if (children.length === 0) {
    context.leftOut.push(`${context.module}.${part}.${component.key} (no fields)`);
    return;
  }
  const field = component.path.at(-1) ?? component.key;
  context.output.definitions[part].push({ ...entry, path: component.path });
  context.output.selections[part].push({
    path: component.path.slice(0, -1),
    selection: { name: field, field, children },
  });
};

/** The module's devices and computed values: sensor values, or controller state. */
const addSensorsAndControllerState = (context: ModuleContext): void => {
  for (const component of context.sources.components) {
    if (component.module !== context.module) continue;
    const sensor = SENSOR_TYPES[component.componentType];
    const controller = CONTROLLER_STATE_TYPES[component.componentType];
    if (sensor) {
      const entry = {
        key: component.key,
        componentType: `SensorComponentType.${sensor}`,
        yardTag: component.yardTag,
        valveType: sensor === "Valve" ? `ValveType.${valveType(component.valveType)}` : undefined,
      };
      addComponent(context, "sensorValues", component, entry, sensor);
    } else if (controller) {
      const entry = {
        key: component.key,
        componentType: `ControllerStateComponentType.${controller}`,
        specLinks: controller === "PIDController" ? component.links : undefined,
      };
      addComponent(context, "controllerState", component, entry, controller);
    } else {
      context.leftOut.push(
        `${context.module}.${component.key} (no type for ${component.componentType})`,
      );
    }
  }
};

/** The thrs-control channel of the module's `kind`, such as `parameters`, if it has one. */
const controllerChannel = (context: ModuleContext, kind: string): Channel | undefined =>
  Object.values(context.sources.thrsControl.channels).find(
    ({ address }) => address === `${CONTROLLER_PREFIX}${context.module}/${kind}`,
  );

/**
 * The actuators thrs-control takes for the module, each a field of its control values topic as
 * thrs-control last actuated it.
 */
const addControlValues = (context: ModuleContext): void => {
  const { thrsControl } = context.sources;
  const channel = controllerChannel(context, "control-values");
  if (!channel) return;
  const path = channel.address.split("/").map(graphqlName);
  for (const [property, actuator] of Object.entries(
    payload(thrsControl, channel)?.properties ?? {},
  )) {
    const control = CONTROL_TYPES[String(actuator.component_type)];
    // Not an actuator, such as `external_available`.
    if (!control) continue;
    const key = graphqlName(property);
    const component: Component = {
      key,
      module: context.module,
      topic: channel.address,
      spec: thrsControl,
      path: [...path, key],
      payload: resolve(thrsControl, actuator),
      componentType: String(actuator.component_type),
    };
    const entry = {
      key,
      componentType: `ControlComponentType.${control}`,
      yardTag: (actuator.yard_tag as string | null) ?? undefined,
      valveType: actuator.valve_type ? `ValveType.${valveType(actuator.valve_type)}` : undefined,
      fieldBounds: fieldBounds(thrsControl, component.payload),
    };
    addComponent(context, "controlValues", component, entry, control);
  }
};

type ParameterKind = keyof typeof Thrs.ParametersType;

/** thrapp's kind for the quantity thrs-control's Spec states for a number (`x-quantity`). */
const PARAMETER_KINDS: Record<string, ParameterKind> = {
  temperature: "Temperature",
  temperature_difference: "dT",
  flow: "Flow",
  flow_ratio: "FlowRatio",
  duration: "Duration",
  power: "Power",
  volume: "Level",
  ratio: "Ratio",
  dutypoint: "Dutypoint",
  valve_position: "FlowControl",
};

/** A boolean is Enabled and an array Tuning; any other parameter needs a known quantity. */
export const parameterKind = (module: string, key: string, schema: Schema): ParameterKind => {
  if (schema.type === "boolean") return "Enabled";
  if (schema.type === "array") return "Tuning";
  const quantity = schema["x-quantity"];
  const kind = typeof quantity === "string" ? PARAMETER_KINDS[quantity] : undefined;
  if (!kind) {
    throw new Error(
      `Parameter ${module}.${key} has no kind: its x-quantity in the thrs-control Spec is ${JSON.stringify(quantity)}`,
    );
  }
  return kind;
};

const BOUND_KEYWORDS = ["minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"] as const;

/** The bounds of a resolved schema, or nothing when it has none. */
export const bounds = (schema: Schema): Thrs.Bounds | undefined => {
  const stated = Object.fromEntries(
    BOUND_KEYWORDS.filter((keyword) => typeof schema[keyword] === "number").map((keyword) => [
      keyword,
      schema[keyword],
    ]),
  );
  return lodash.isEmpty(stated) ? undefined : stated;
};

/** The bounds of each field of an actuator's payload that has any; a stamped field's are its value's. */
export const fieldBounds = (
  spec: Spec,
  actuator: Schema | undefined,
): Record<string, Thrs.Bounds> | undefined => {
  const stated = Object.entries(actuator?.properties ?? {}).flatMap(([property, schema]) => {
    const resolved = resolve(spec, schema);
    const value = resolve(spec, resolved?.properties?.Value) ?? resolved;
    const valueBounds = value && bounds(value);
    return valueBounds ? [[graphqlName(property), valueBounds] as const] : [];
  });
  return stated.length > 0 ? Object.fromEntries(stated) : undefined;
};

/** The parameters thrs-control takes for the module, each a field of its parameters topic. */
const addParameters = (context: ModuleContext): void => {
  const { thrsControl } = context.sources;
  const channel = controllerChannel(context, "parameters");
  if (!channel) return;
  const path = channel.address.split("/").map(graphqlName);
  for (const [property, schema] of Object.entries(
    payload(thrsControl, channel)?.properties ?? {},
  )) {
    const key = graphqlName(property);
    const resolved = resolve(thrsControl, schema) ?? schema;
    context.output.definitions.parameters.push({
      key,
      componentType: `ParametersType.${parameterKind(context.module, key, resolved)}`,
      path: [...path, key],
      description: schema.description,
      default: schema.default,
      bounds: bounds(resolved),
    });
    context.output.selections.parameters.push({
      path,
      selection: { name: key, field: key, children: [] },
    });
  }
};

/** The paths in a Link value: a path, a list of them, or an object such as `{"sum": [...]}`. */
export const linkPaths = (value: unknown): string[] => {
  if (typeof value === "string") return [value];
  if (Array.isArray(value)) return value.flatMap(linkPaths);
  if (value && typeof value === "object") {
    // A computed value names no field.
    return Object.entries(value).flatMap(([key, item]) =>
      key === "computed" ? [] : linkPaths(item),
    );
  }
  // A fixed number, such as an output limit.
  return [];
};

/** The definition key of the component or parameter a path reads, such as `drivesPump1`. */
export const linkKey = (path: string): string => graphqlName(path.split(".")[0]);

/**
 * Resolves each PID controller's Links to keys of its module's definitions: its actuators to
 * control values, its measurements to sensor values, or to the control values of a component
 * thrapp has no sensor values for (the adsorption chiller), its Target and output limits to
 * parameters.
 * Fails on a Link to a key the definitions lack, so a renamed field breaks the generation instead
 * of a tooltip.
 */
const resolveControllerLinks = (context: ModuleContext, unresolved: string[]): void => {
  const { definitions } = context.output;
  const keys = (part: Part) => new Set(definitions[part].map(({ key }) => key));
  const known = {
    controlValues: keys("controlValues"),
    sensorValues: keys("sensorValues"),
    parameters: keys("parameters"),
  };
  for (const entry of definitions.controllerState) {
    const { specLinks } = entry;
    delete entry.specLinks;
    if (!specLinks) continue;
    const resolved = (role: string, ...parts: (keyof typeof known)[]): string[] =>
      [...new Set(linkPaths(specLinks[role]).map(linkKey))].filter((key) => {
        if (parts.some((part) => known[part].has(key))) return true;
        unresolved.push(
          `${context.module}.${entry.key}: its ${role} ${key} is no ${parts.join(" or ")}`,
        );
        return false;
      });
    const [lowest] = Array.isArray(specLinks.output_limits) ? specLinks.output_limits : [];
    entry.links = {
      actuators: resolved("actuator", "controlValues"),
      measurements: resolved("measurement", "sensorValues", "controlValues"),
      targets: resolved("target", "parameters"),
      outputMinimum:
        typeof lowest === "string" ? resolved("output_limits", "parameters")[0] : undefined,
    };
  }
};

/**
 * Fails when two selections of the same component, such as a pump's sensor and control values,
 * give one response name to different fields: a query spreading both fragments merges them.
 */
const checkMergeable = (modules: Record<string, ModuleOutput>): void => {
  const fields = new Map<string, string>();
  const visit = (at: string, { name, field, children }: Selection) => {
    const node = `${at}/${name}`;
    const known = fields.get(node);
    if (known !== undefined && known !== field) {
      throw new Error(`${node} selects both ${known} and ${field}`);
    }
    fields.set(node, field);
    children.forEach((child) => visit(node, child));
  };
  for (const { selections } of Object.values(modules)) {
    for (const { path, selection } of Object.values(selections).flat()) {
      visit(path.join("/"), selection);
    }
  }
};

interface Generated {
  modules: Record<string, ModuleOutput>;
  topics: Record<string, string>;
  leftOut: string[];
}

const generate = (
  marpower: Spec,
  thrsControl: Spec,
  atpx: Spec,
  termodinamica: Spec,
): Generated => {
  const all = [
    ...components(marpower, DEVICE_PREFIX, deviceModule, isShown),
    ...components(thrsControl, CONTROLLER_PREFIX, controllerModule),
  ];
  const sources: Sources = { thrsControl, components: all };
  const leftOut: string[] = [];
  const unresolved: string[] = [];
  // zero-data's modules and thrs-control's: a module may have devices and no controller.
  const moduleNames = [...new Set(all.map(({ module }) => module))].toSorted();
  const modules = Object.fromEntries(
    moduleNames.map((module) => {
      const output = { definitions: emptyParts(() => []), selections: emptyParts(() => []) };
      const context: ModuleContext = { module, sources, output, leftOut };
      addSensorsAndControllerState(context);
      addControlValues(context);
      addParameters(context);
      resolveControllerLinks(context, unresolved);
      return [module, output];
    }),
  );
  const atpxWaterTemperature = addAtpxWaterTemperature(atpx, modules);
  const termodinamicaHeatPump = addTermodinamicaHeatPump(termodinamica, sources, modules, leftOut);
  checkMergeable(modules);
  if (unresolved.length > 0) {
    throw new Error(`Controller Links to unknown keys:\n${unresolved.join("\n")}`);
  }
  return {
    modules,
    topics: Object.fromEntries([
      ...all.map(({ key, topic }) => [key, topic]),
      atpxWaterTemperature,
      termodinamicaHeatPump,
    ]),
    leftOut,
  };
};

// ============================================================================
// Enums
// ============================================================================

/** The API's root fields of thrapp's topics: `marpower` and `thrs`. */
const ROOTS = [DEVICE_PREFIX, CONTROLLER_PREFIX].map((prefix) => graphqlName(prefix.split("/")[0]));

/** The enums of the fields under the API's `roots`, by name. */
export const enumsUnder = (schema: GraphQLSchema, roots: string[]): GraphQLEnumType[] => {
  const seen = new Set<string>();
  const enums: GraphQLEnumType[] = [];
  const visit = (type: GraphQLNamedType): void => {
    if (seen.has(type.name)) return;
    seen.add(type.name);
    if (isEnumType(type)) enums.push(type);
    if (isObjectType(type)) {
      Object.values(type.getFields()).forEach((field) => visit(getNamedType(field.type)));
    }
  };
  const fields = schema.getQueryType()?.getFields() ?? {};
  for (const root of roots) {
    const field = fields[root];
    if (!field) throw new Error(`The MQTT GraphQL API has no root field ${root}`);
    visit(getNamedType(field.type));
  }
  return enums.toSorted((a, b) => a.name.localeCompare(b.name));
};

/**
 * A GraphQL enum value as a TypeScript enum member, in PascalCase as graphql-codegen names them
 * (`BOOSTING_HEATPUMP` → `BoostingHeatpump`), with a leading `_` before a digit.
 */
export const enumMemberName = (value: string): string => {
  const name = value
    .split("_")
    .filter((word) => word.length > 0)
    .map((word) => capitalize(word.toLowerCase()))
    .join("");
  return /^[0-9]/.test(name) ? `_${name}` : name;
};

/** A GraphQL enum as a TypeScript enum of the values the API serves. */
export const renderEnum = (type: GraphQLEnumType): string => {
  const values = type.getValues().map(({ name }) => ({ member: enumMemberName(name), name }));
  const members = values.map(({ member }) => member);
  const repeated = members.find((member, index) => members.indexOf(member) !== index);
  if (repeated) throw new Error(`${type.name} has two values named ${repeated} in TypeScript`);
  return `export enum ${type.name} {\n${values
    .map(({ member, name }) => `  ${member} = "${name}",`)
    .join("\n")}\n}`;
};

// ============================================================================
// Output
// ============================================================================

/**
 * One selection set from selections at their paths, nesting shared path segments once. Branches
 * and components are sorted, the way the definitions sort their components.
 */
const render = (entries: PathSelection[], indent = "  "): string => {
  const branches = lodash.groupBy(
    entries.filter(({ path }) => path.length > 0),
    ({ path }) => path[0],
  );
  const byName = (a: string, b: string) => a.localeCompare(b);
  return [
    ...Object.entries(branches)
      .toSorted(([a], [b]) => byName(a, b))
      .map(
        ([segment, nested]) =>
          `${indent}${segment} {\n${render(
            nested.map(({ path, selection }) => ({ path: path.slice(1), selection })),
            `${indent}  `,
          )}\n${indent}}`,
      ),
    ...entries
      .filter(({ path }) => path.length === 0)
      .toSorted((a, b) => byName(a.selection.name, b.selection.name))
      .map(({ selection }) => renderSelection(selection, indent)),
  ].join("\n");
};

const renderSelection = ({ name, field, children }: Selection, indent: string): string => {
  const head = name === field ? field : `${name}: ${field}`;
  if (children.length === 0) return `${indent}${head}`;
  if (children.every((child) => child.children.length === 0)) {
    return `${indent}${head} { ${children.map((child) => renderSelection(child, "")).join(" ")} }`;
  }
  return `${indent}${head} {\n${children
    .map((child) => renderSelection(child, `${indent}  `))
    .join("\n")}\n${indent}}`;
};

const constName = (module: string, part: Part, suffix: string) =>
  `${screamingSnakeCase(module)}_${screamingSnakeCase(part)}_${suffix}`;

const renderEntry = ({
  key,
  componentType,
  path,
  yardTag,
  valveType,
  description,
  default: defaultValue,
  bounds: valueBounds,
  fieldBounds: valueFieldBounds,
  stampedOnce,
  links,
}: DefinitionEntry): string =>
  [
    `  ${key}: {`,
    yardTag ? `    yardTag: "${yardTag}",` : undefined,
    `    componentType: ${componentType},`,
    valveType ? `    valveType: ${valveType},` : undefined,
    description ? `    description: ${JSON.stringify(description)},` : undefined,
    defaultValue === undefined ? undefined : `    default: ${JSON.stringify(defaultValue)},`,
    valueBounds ? `    bounds: ${JSON.stringify(valueBounds)},` : undefined,
    valueFieldBounds ? `    fieldBounds: ${JSON.stringify(valueFieldBounds)},` : undefined,
    stampedOnce ? "    stampedOnce: true," : undefined,
    links ? `    links: ${JSON.stringify(links)},` : undefined,
    `    path: ${JSON.stringify(path)},`,
    "  },",
  ]
    .filter((line) => line !== undefined)
    .join("\n");

/** The type a part's definition must satisfy, so the type check catches a wrong shape. */
const DEFINITION_TYPES: Record<Part, string> = {
  sensorValues: "SensorDefinitions",
  controlValues: "ControlDefinitions",
  parameters: "ParameterDefinitions",
  controllerState: "ControllerStateDefinitions",
};

/** The keys of the PID controllers that drive or measure each component, by `<module>:<key>`. */
export const controllersByComponent = (
  modules: Record<string, ModuleOutput>,
): Record<string, string[]> => {
  const byComponent: Record<string, string[]> = {};
  for (const [module, { definitions }] of Object.entries(modules)) {
    for (const { key, links } of definitions.controllerState) {
      if (!links) continue;
      for (const component of new Set([...links.actuators, ...links.measurements])) {
        (byComponent[`${module}:${component}`] ??= []).push(key);
      }
    }
  }
  return Object.fromEntries(
    Object.entries(byComponent)
      .toSorted(([a], [b]) => a.localeCompare(b))
      .map(([component, keys]) => [component, keys.toSorted()]),
  );
};

const write = ({ modules, topics, leftOut }: Generated): void => {
  const header = "// Generated by scripts/generate-mqtt-graphql-queries.ts. Do not edit.";
  // A part without components has no definition or fragment: an empty selection is invalid.
  const definitions = Object.entries(modules).flatMap(([module, { definitions }]) =>
    (Object.entries(definitions) as [Part, DefinitionEntry[]][])
      .filter(([, entries]) => entries.length > 0)
      .map(
        ([part, entries]) =>
          `export const ${constName(module, part, "DEFINITION")} = {\n${entries
            .toSorted((a, b) => a.key.localeCompare(b.key))
            .map(renderEntry)
            .join("\n")}\n} as const satisfies ${DEFINITION_TYPES[part]};`,
      ),
  );
  // Every module with all four parts, as `ModuleDefinition` has them; a part without
  // components is empty.
  const moduleMap = Object.entries(modules)
    .map(
      ([module, { definitions }]) =>
        `  ${module}: {\n${(Object.keys(DEFINITION_TYPES) as Part[])
          .map(
            (part) =>
              `    ${part}: ${definitions[part].length > 0 ? constName(module, part, "DEFINITION") : "{}"},`,
          )
          .join("\n")}\n  },`,
    )
    .join("\n");
  fs.writeFileSync(
    DEFINITIONS_OUTPUT,
    [
      header,
      "import {",
      "  ControlComponentType,",
      "  ControlDefinitions,",
      "  ControllerStateComponentType,",
      "  ControllerStateDefinitions,",
      "  ModuleDefinition,",
      "  ParameterDefinitions,",
      "  ParametersType,",
      "  SensorComponentType,",
      "  SensorDefinitions,",
      "  ValveType,",
      '} from "@/modules/thrapp/types/thrs";',
      "",
      ...definitions.toSorted().flatMap((definition) => [definition, ""]),
      "/** The definitions of every module, by module and part. */",
      `export const MQTT_GRAPHQL_DEFINITIONS = {\n${moduleMap}\n} as const satisfies Record<string, ModuleDefinition>;`,
      "",
      "/** The PID controllers that drive or measure each component, by `<module>:<key>`. */",
      `export const CONTROLLERS_BY_COMPONENT: Record<string, readonly string[]> = ${JSON.stringify(
        controllersByComponent(modules),
        null,
        2,
      )};`,
      "",
      "/** The MQTT topic of each component, by technical name. */",
      `export const MQTT_TOPICS = ${JSON.stringify(topics, null, 2)} as const satisfies Record<string, string>;`,
      "",
      "/** What thrapp would show but the Specs give no thrapp type, field or topic for. */",
      `export const MQTT_GRAPHQL_LEFT_OUT = ${JSON.stringify(leftOut.toSorted(), null, 2)};`,
      "",
    ].join("\n"),
  );

  // A fragment on `Query`: a module part spans several roots (`marpower`, `thrs`), and a view
  // query spreads the fragments it needs (`...DhwSensorValues`).
  const fragmentName = (module: string, part: Part) => `${capitalize(module)}${capitalize(part)}`;
  const queries = Object.entries(modules).flatMap(([module, { selections }]) =>
    (Object.entries(selections) as [Part, PathSelection[]][])
      .filter(([, entries]) => entries.length > 0)
      .map(
        ([part, entries]) =>
          `export const ${constName(module, part, "FRAGMENT")} = \`\nfragment ${fragmentName(module, part)} on Query {\n${render(entries)}\n}\n\`;`,
      ),
  );
  fs.writeFileSync(
    QUERIES_OUTPUT,
    [header, "", ...queries.toSorted().flatMap((query) => [query, ""])].join("\n"),
  );

  if (leftOut.length > 0) {
    console.log(`Left out ${leftOut.length}; see MQTT_GRAPHQL_LEFT_OUT in the definitions.`);
  }
};

const writeEnums = (schema: GraphQLSchema): void => {
  fs.writeFileSync(
    ENUMS_OUTPUT,
    [
      "// Generated by scripts/generate-mqtt-graphql-queries.ts. Do not edit.",
      "// The MQTT GraphQL API's enums under thrapp's roots, with the values it serves.",
      "",
      ...enumsUnder(schema, ROOTS).flatMap((type) => [renderEnum(type), ""]),
    ].join("\n"),
  );
};

const main = (): void => {
  if (!process.argv.includes("--skip-specs")) {
    console.log("Generating the AsyncAPI Specs and the MQTT GraphQL API's schema ...");
    execSync("just generate_specs", { cwd: REPO, stdio: "inherit" });
  }
  write(
    generate(
      readSpec("marpower.json"),
      readSpec("thrs-control.json"),
      readSpec("atpx.json"),
      readSpec("termodinamica.json"),
    ),
  );
  writeEnums(buildSchema(fs.readFileSync(SCHEMA, "utf8")));
  // Format like the rest of the code, so a regeneration only differs where the Specs do.
  const outputs = [DEFINITIONS_OUTPUT, QUERIES_OUTPUT, ENUMS_OUTPUT];
  const files = outputs.join(" ");
  execSync(`pnpm oxlint --fix ${files} && pnpm eslint --fix ${files} && pnpm oxfmt ${files}`, {
    cwd: ZERO_UI,
    stdio: "inherit",
  });
  console.log(`Wrote ${outputs.map((output) => path.relative(ZERO_UI, output)).join(", ")}.`);
};

if (import.meta.url === `file://${process.argv[1]}`) main();

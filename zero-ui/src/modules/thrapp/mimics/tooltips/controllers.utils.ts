import { DEFINITIONS, ThrsDefinitions } from "@/modules/thrapp/lib/consts";
import { CONTROLLERS_BY_COMPONENT } from "@/modules/thrapp/lib/definitions.generated";
import {
  ControllerLinks,
  ControllerStateComponentType,
  ModuleDefinition,
  ParametersType,
  SensorComponentType,
} from "@/modules/thrapp/types/thrs";
import { ModuleField } from "../providers/providers.types";

/** A PID controller's tooltip rows: the controller and the fields it links to, by role. */
export type PIDControllerSources = {
  /** How its Target and measurement render. */
  type: SensorComponentType.Temperature | SensorComponentType.Flow;
  controller: ModuleField<ControllerStateComponentType.PIDController>;
  actuators: ModuleField[];
  measurements: ModuleField[];
  /** Every Parameter its Target may follow. */
  targets: ModuleField<ParametersType>[];
  outputMinimum?: ModuleField<ParametersType>;
};

const MODULES: Record<keyof ThrsDefinitions, ModuleDefinition> = DEFINITIONS;

const TEMPERATURES: ReadonlySet<string> = new Set([
  SensorComponentType.Temperature,
  SensorComponentType.CalculatedTemperature,
]);

const FLOWS: ReadonlySet<string> = new Set([ParametersType.Flow, ParametersType.FlowControl]);

const links = (module: keyof ThrsDefinitions, key: string): ControllerLinks | undefined => {
  const definition = MODULES[module].controllerState[key];
  return definition && "links" in definition ? definition.links : undefined;
};

const control = (module: keyof ThrsDefinitions, key: string): ModuleField | undefined => {
  const definition = MODULES[module].controlValues[key];
  return definition ? [definition.componentType, module, key, null] : undefined;
};

/** A measured component, as a sensor, or as an actuator thrapp has no sensor values for. */
const measured = (module: keyof ThrsDefinitions, key: string): ModuleField | undefined => {
  const definition = MODULES[module].sensorValues[key];
  return definition ? [definition.componentType, module, key, null] : control(module, key);
};

const parameter = (
  module: keyof ThrsDefinitions,
  key: string,
): ModuleField<ParametersType> | undefined => {
  const definition = MODULES[module].parameters[key];
  return definition ? [definition.componentType, module, key, null] : undefined;
};

const defined = <T>(value: T | undefined): value is T => value !== undefined;

/** Temperature when it works towards or measures a temperature, flow otherwise. */
const typeOf = (
  targets: ModuleField<ParametersType>[],
  measurements: ModuleField[],
): PIDControllerSources["type"] => {
  if (targets.some(([kind]) => kind === ParametersType.Temperature)) {
    return SensorComponentType.Temperature;
  }
  if (targets.some(([kind]) => FLOWS.has(kind))) return SensorComponentType.Flow;
  return measurements.some(([kind]) => kind !== undefined && TEMPERATURES.has(kind))
    ? SensorComponentType.Temperature
    : SensorComponentType.Flow;
};

/**
 * The PID controllers that drive or measure any of `fields`' components, each once, with the
 * fields they link to, from the controllers' Links in the thrs-control Spec.
 */
export const componentControllers = (
  fields: readonly (ModuleField | undefined)[],
): PIDControllerSources[] => {
  const seen = new Set<string>();
  return fields.filter(defined).flatMap(([, module, key]) =>
    (CONTROLLERS_BY_COMPONENT[`${module}:${key}`] ?? []).flatMap((controller) => {
      const linked = links(module, controller);
      if (!linked || seen.has(`${module}:${controller}`)) return [];
      seen.add(`${module}:${controller}`);
      const targets = linked.targets.map((target) => parameter(module, target)).filter(defined);
      const measurements = linked.measurements
        .map((measurement) => measured(module, measurement))
        .filter(defined);
      return [
        {
          type: typeOf(targets, measurements),
          controller: [ControllerStateComponentType.PIDController, module, controller, null],
          actuators: linked.actuators.map((actuator) => control(module, actuator)).filter(defined),
          measurements,
          targets,
          outputMinimum: linked.outputMinimum ? parameter(module, linked.outputMinimum) : undefined,
        },
      ];
    }),
  );
};

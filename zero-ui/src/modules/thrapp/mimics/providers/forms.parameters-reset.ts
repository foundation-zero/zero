import i18n from "@/i18n";
import { ControlledModule, DEFINITIONS } from "@/modules/thrapp/lib/consts";
import {
  ParameterDefinition,
  ParameterDefinitions,
  ParametersType,
} from "@/modules/thrapp/types/thrs";
import { computed, ref, Ref } from "vue";
import { getMimicDataProvider } from ".";

export interface ParametersResetContext {
  /** Whether every setpoint is loaded and one of them is off its default. */
  isResettable: Ref<boolean>;
  error: Ref<string | undefined>;
  reset(): Promise<void>;
}

type Setpoint = Exclude<ParametersType, ParametersType.Tuning>;

const isSetpoint = (definition: ParameterDefinition): definition is ParameterDefinition<Setpoint> =>
  definition.componentType !== ParametersType.Tuning;

/** Resets a module's setpoints, all its parameters but the PID tunings, to their defaults. */
export const createParametersResetContext = (module: ControlledModule): ParametersResetContext => {
  const { getParameter, setParameters } = getMimicDataProvider();
  const definitions: ParameterDefinitions = DEFINITIONS[module].parameters;
  const setpoints = Object.entries(definitions).flatMap(([field, definition]) =>
    isSetpoint(definition)
      ? [
          {
            field,
            definition,
            value: getParameter([definition.componentType, module, field, null]),
          },
        ]
      : [],
  );
  const error = ref<string>();
  const isPending = ref(false);

  const isResettable = computed(
    () =>
      !isPending.value &&
      setpoints.every(({ value }) => value.value !== undefined) &&
      setpoints.some(({ definition, value }) => value.value !== definition.default),
  );

  async function reset() {
    error.value = undefined;
    isPending.value = true;

    try {
      await setParameters(
        module,
        Object.fromEntries(setpoints.map(({ field, definition }) => [field, definition.default])),
      );
    } catch (err) {
      error.value = i18n.global.t("thrapp.errors.parametersNotReset", {
        error: (err as Error).message,
      });
    } finally {
      isPending.value = false;
    }
  }

  return { isResettable, error, reset };
};

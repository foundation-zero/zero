import { stamp } from "@/modules/common/lib/utils";
import { MimicComponentState } from "@/modules/thrapp/mimics/components";
import {
  createMimicDataProvider,
  DEFAULT_SENSOR_FIELD_VALUE_FIELD,
  type MimicDataProvider,
  type ModuleField,
} from "@/modules/thrapp/mimics/providers";
import { computed, toRef, type Ref } from "vue";

/**
 * Gives the `SensorValue`s inside the value `valueOf` has for their source, or none. The Conning
 * display only reads: it has no controls or parameters, and sets nothing.
 */
export function provideConningValues(valueOf: (source: ModuleField) => Ref<unknown> | undefined) {
  const unknownValue = () => toRef(undefined);

  createMimicDataProvider({
    getSensorValue: ((source: ModuleField) => {
      const value = valueOf(source);
      if (!value) return unknownValue();

      const field =
        DEFAULT_SENSOR_FIELD_VALUE_FIELD[
          source[0] as keyof typeof DEFAULT_SENSOR_FIELD_VALUE_FIELD
        ];
      return computed(() => ({ [field]: stamp(value.value) }));
    }) as MimicDataProvider["getSensorValue"],
    getControlValue: unknownValue as MimicDataProvider["getControlValue"],
    getParameter: unknownValue as MimicDataProvider["getParameter"],
    getControllerState: unknownValue as MimicDataProvider["getControllerState"],
    setParameter: async () => {},
    setParameters: async () => {},
    setControlValue: async () => {},
    getComponentState: () => toRef(MimicComponentState.Normal),
  });
}

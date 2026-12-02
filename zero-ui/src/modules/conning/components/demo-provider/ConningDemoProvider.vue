<script setup lang="ts">
import { stamp } from "@/modules/common/lib/utils";
import { MimicComponentState } from "@/modules/thrapp/mimics/components";
import {
  createMimicDataProvider,
  DEFAULT_SENSOR_FIELD_VALUE_FIELD,
  type MimicDataProvider,
  type ModuleField,
} from "@/modules/thrapp/mimics/providers";
import { computed, effectScope, onScopeDispose, toRef, type Ref } from "vue";
import { getDemoValue, type DemoValueOf } from "../../lib/demo.utils";

/**
 * Shows each source's demo value (see `withDemo`), the same value wherever the source is used,
 * so a bar and its number agree. Sources without one stay unknown.
 */
const scope = effectScope(true);
onScopeDispose(() => scope.stop());

const values = new WeakMap<ModuleField, Ref<unknown>>();

const demoValueOf: DemoValueOf = (source) => {
  if (!values.has(source)) {
    const demo = getDemoValue(source);
    if (demo)
      values.set(
        source,
        scope.run(() => demo(demoValueOf))!,
      );
  }
  return values.get(source);
};

const unknownValue = () => toRef(undefined);

createMimicDataProvider({
  getSensorValue: ((source: ModuleField) => {
    const value = demoValueOf(source);
    if (!value) return unknownValue();

    const field =
      DEFAULT_SENSOR_FIELD_VALUE_FIELD[source[0] as keyof typeof DEFAULT_SENSOR_FIELD_VALUE_FIELD];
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
</script>

<template>
  <slot />
</template>

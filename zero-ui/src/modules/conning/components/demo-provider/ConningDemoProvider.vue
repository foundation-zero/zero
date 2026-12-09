<script setup lang="ts">
import type { ModuleField } from "@/modules/thrapp/mimics/providers";
import { effectScope, onScopeDispose, type Ref } from "vue";
import { getDemoValue, type DemoValueOf } from "../../lib/demo.utils";
import { provideConningValues } from "../../lib/provider.utils";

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

provideConningValues(demoValueOf);
</script>

<template>
  <slot />
</template>

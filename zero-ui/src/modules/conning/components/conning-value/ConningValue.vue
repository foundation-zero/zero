<script setup lang="ts" generic="Value">
import { useDemoMode } from "@common/lib/demo";
import { DerivedValue, SensorValue, type ModuleField } from "@/modules/thrapp/mimics/providers";
import type { SensorComponentType } from "@/modules/thrapp/types/thrs";

/**
 * A value that is served live: the renderers inside show `value`, or, in demo mode, the demo value
 * of `demo`, a placeholder source with a demo value.
 */
const props = defineProps<{ value: Value | undefined; demo: ModuleField<SensorComponentType> }>();

const isDemo = useDemoMode();
</script>

<template>
  <SensorValue
    v-if="isDemo"
    :source="props.demo"
  >
    <slot />
  </SensorValue>
  <DerivedValue
    v-else
    :value="props.value"
  >
    <slot />
  </DerivedValue>
</template>

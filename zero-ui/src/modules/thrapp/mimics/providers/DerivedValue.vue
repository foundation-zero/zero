<script setup lang="ts" generic="Value">
import { toRef } from "vue";
import { provideFieldValue } from ".";

/**
 * Provides a value worked out from other fields, such as a relative bearing from a bearing and a
 * heading, as the field value, so the renderers inside show it like a sensor value.
 */
const props = defineProps<{ value: Value | undefined }>();

provideFieldValue(toRef(props, "value"));
</script>

<template>
  <slot />
</template>

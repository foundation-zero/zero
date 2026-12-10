<script setup lang="ts">
import { useUIStore } from "@common/stores/ui";
import { storeToRefs } from "pinia";
import { computed, HTMLAttributes } from "vue";

const { breakpoints } = storeToRefs(useUIStore());

import DialogTitle from "@components/dialog/DialogTitle.vue";
import DrawerTitle from "@components/drawer/DrawerTitle.vue";

const wrapper = computed(() => (breakpoints.value.phone ? DrawerTitle : DialogTitle));
const props = defineProps<{
  class?: HTMLAttributes["class"];
}>();
</script>

<template>
  <component
    :is="wrapper"
    v-bind="props"
  >
    <slot />
  </component>
</template>

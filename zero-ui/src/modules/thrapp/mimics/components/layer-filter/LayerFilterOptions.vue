<script setup lang="ts">
import { cn, tScoped } from "@/modules/common/lib/utils";
import type { HTMLAttributes } from "vue";
import { LayerFilterOption, useLayerFilterContext } from "./layer-filter.provider";
import LayerToggle from "./LayerToggle.vue";

const props = defineProps<{ options: LayerFilterOption[]; class?: HTMLAttributes["class"] }>();

const t = tScoped("thrapp.labels.layerFilters");
const { isFilterActive, setFilter } = useLayerFilterContext();
</script>

<template>
  <ul :class="cn('flex flex-col gap-2', props.class)">
    <li
      v-for="option in options"
      :key="option"
    >
      <LayerToggle
        :model-value="isFilterActive(option)"
        @update:model-value="setFilter(option, $event)"
      >
        {{ t(option) }}
      </LayerToggle>
    </li>
  </ul>
</template>

<script setup lang="ts">
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { cn, tScoped } from "@/modules/common/lib/utils";
import { useId, type HTMLAttributes } from "vue";
import { LayerToggle } from "../layer-filter";
import { BIMINI_LAYERS, BIMINI_OVERLAYS, BiminiOverlay } from "./bimini-view.consts";
import { useBiminiViewContext } from "./bimini-view.utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const t = tScoped("thrapp.labels");
const { overlay, isLayerVisible, setLayer } = useBiminiViewContext();
const overlayLabel = useId();

// A segmented control always has one segment selected: clicking it again keeps it.
const selectOverlay = (value: BiminiOverlay | undefined) => {
  if (value) {
    overlay.value = value;
  }
};
</script>

<template>
  <div :class="cn('flex flex-col gap-2', props.class)">
    <h3
      :id="overlayLabel"
      class="font-ui! text-sm leading-3.5! font-medium"
    >
      {{ t("panelOverlay") }}
    </h3>
    <ToggleGroup
      :aria-labelledby="overlayLabel"
      :model-value="overlay"
      type="single"
      class="bg-background-dull gap-0.5 rounded-lg border p-0.5"
      @update:model-value="selectOverlay"
    >
      <ToggleGroupItem
        v-for="option in BIMINI_OVERLAYS"
        :key="option"
        :value="option"
        data-slot="bimini-overlay"
        class="h-auto rounded-md px-2 py-1.5 leading-3.5 first:rounded-md last:rounded-md hover:bg-transparent hover:text-foreground data-[state=on]:bg-attention data-[state=on]:text-background"
      >
        {{ t(`biminiOverlays.${option}`) }}
      </ToggleGroupItem>
    </ToggleGroup>

    <hr class="my-1 border-border-subtle" />

    <h3 class="font-ui! text-sm leading-3.5! font-medium">{{ t("layers") }}</h3>
    <ul class="flex flex-col gap-2">
      <li
        v-for="layer in BIMINI_LAYERS"
        :key="layer"
      >
        <LayerToggle
          :model-value="isLayerVisible(layer)"
          @update:model-value="setLayer(layer, $event)"
        >
          {{ t(`biminiLayers.${layer}`) }}
        </LayerToggle>
      </li>
    </ul>
  </div>
</template>

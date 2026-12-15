<script setup lang="ts">
import { FlowCircuit, FlowPath } from "../../../components/flow";
import { LayerFilterOption } from "../../../components/layer-filter/layer-filter.provider";
import LayerFilter from "../../../components/layer-filter/LayerFilter.vue";
import { usePvtOwnersFlows } from "../pvt-owners.utils";

/**
 * FIGMA_URL: https://www.figma.com/design/DDNAUHsV56fQMTh3Ej76gL/App-screens---On-board-monitoring?node-id=11798-308851
 *
 * The Figma flows lie on this mimic's pipes. Its headers are drawn as paths, with the stroke
 * inside the Figma rectangle, so they pulse with the rest of the flows.
 */

const { strings, flowing, rate, colour, headerColour } = usePvtOwnersFlows();
</script>

<template>
  <LayerFilter :filter="LayerFilterOption.Flows">
    <FlowCircuit
      :flowing="flowing"
      :rate="rate"
    >
      <g :class="colour">
        <path
          :class="headerColour"
          stroke-dasharray="none"
          d="M1.53 7.57H724.28V27.65H1.53Z"
        />
        <path
          :class="headerColour"
          stroke-dasharray="none"
          d="M1.53 569.29H724.28V589.37H1.53Z"
        />
        <path d="M724.89 17.83L951.77 17.83L951.77 214.34" />
        <path d="M951.77 401.2L951.77 580.54L725 580.54" />

        <FlowPath :open="strings[1]">
          <path d="M44.01 568.71L44.01 28.31" />
        </FlowPath>
        <FlowPath :open="strings[2]">
          <path d="M170.01 568.71L170.01 28.31" />
        </FlowPath>
        <FlowPath :open="strings[3]">
          <path d="M296.01 568.71L296.01 28.31" />
        </FlowPath>
        <FlowPath :open="strings[4]">
          <path d="M422.01 568.71L422.01 28.31" />
        </FlowPath>
        <FlowPath :open="strings[5]">
          <path d="M548.01 568.71L548.01 28.31" />
        </FlowPath>
        <FlowPath :open="strings[6]">
          <path d="M674.01 568.71L674.01 28.31" />
        </FlowPath>
      </g>
    </FlowCircuit>
  </LayerFilter>
</template>

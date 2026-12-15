<script setup lang="ts">
import { FlowCircuit, FlowPath } from "../../../components/flow";
import { LayerFilterOption } from "../../../components/layer-filter/layer-filter.provider";
import LayerFilter from "../../../components/layer-filter/LayerFilter.vue";
import { DcGroup, useDcGroupFlows } from "../../dc/dc.utils";

const props = defineProps<{ group: DcGroup }>();

const { flowing, rate, branches, supplyColour, returnColour } = useDcGroupFlows(props.group);
</script>

<template>
  <LayerFilter :filter="LayerFilterOption.Flows">
    <FlowCircuit
      :flowing="flowing"
      :rate="rate"
    >
      <FlowPath :open="flowing">
        <path
          :class="supplyColour"
          d="M909.8 373.74H635.56"
        />
        <path
          :class="returnColour"
          d="M710.6 253.13H910"
        />
      </FlowPath>
      <FlowPath :open="branches[0]">
        <path
          :class="supplyColour"
          d="M635.56 373.74V257.58C638.32 257.58 640.4 255.56 640.4 253.07C640.4 250.59 638.32 248.6 635.56 248.6V160.2H200.94"
        />
        <path
          :class="returnColour"
          d="M201.25 39.22H710.6V253.13"
        />
      </FlowPath>
      <FlowPath :open="branches[1]">
        <path
          :class="supplyColour"
          d="M635.56 373.74H202.16"
        />
        <path
          :class="returnColour"
          d="M201.25 253.13H710.6"
        />
      </FlowPath>
      <!-- The stretches a group draws below the pair, as Brightloops AFT does. -->
      <slot
        :branches="branches"
        :supply-colour="supplyColour"
        :return-colour="returnColour"
      />
    </FlowCircuit>
  </LayerFilter>
</template>

<script setup lang="ts">
import { FlowPath } from "../../../components/flow";
import PairFlows from "../../dc-converter-pair/layers/Flows.vue";
</script>

<template>
  <PairFlows group="aft">
    <template #default="{ branches, supplyColour, returnColour }">
      <!-- Brightloops AFT 2 and 1, below the pair: branches 2 and 3 from the top. -->
      <FlowPath :open="branches[2] || branches[3]">
        <path
          :class="supplyColour"
          d="M635.56 373.74V456.7C638.32 456.7 640.4 458.69 640.4 461.17C640.4 463.66 638.32 465.66 635.56 465.66V583.09"
        />
        <path
          :class="returnColour"
          d="M710.6 461.16V377.64C713.36 377.64 715.45 375.62 715.45 373.14C715.45 370.65 713.36 368.65 710.6 368.65V253.13"
        />
      </FlowPath>
      <FlowPath :open="branches[2]">
        <path
          :class="supplyColour"
          d="M635.56 583.09H200.94"
        />
        <path
          :class="returnColour"
          d="M201.25 461.16H710.6"
        />
      </FlowPath>
      <FlowPath :open="branches[3]">
        <path
          :class="supplyColour"
          d="M635.56 583.09V650.21C638.32 650.21 640.47 652.21 640.47 654.69C640.47 657.18 638.32 659.23 635.56 659.23V779.38H200.94"
        />
        <path
          :class="returnColour"
          d="M201.25 654.74H710.6V461.16"
        />
      </FlowPath>
    </template>
  </PairFlows>
</template>

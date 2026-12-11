<script setup lang="ts">
import { FlowCircuit, FlowPath } from "../../../components/flow";
import { LayerFilterOption } from "../../../components/layer-filter/layer-filter.provider";
import LayerFilter from "../../../components/layer-filter/LayerFilter.vue";
import { usePcmFlows } from "../pcm.utils";

/**
 * FIGMA_URL: https://www.figma.com/design/DDNAUHsV56fQMTh3Ej76gL/App-screens---On-board-monitoring?node-id=9671-297521
 *
 * The Figma flows sit 92.13 px right of and 31.34 px below this mimic's pipes; the paths are moved
 * onto the pipes.
 */

const {
  flowing,
  rate,
  colour,
  pvtSupplies,
  thrustersSupply,
  producersSupply,
  toBatteries,
  recirculates,
  batteries,
  batteries2To4,
  batteries3To4,
  battery1,
  battery2,
  battery3,
  battery4,
  batteries1To2,
  batteries1To3,
  batteriesToProducers,
  sharedReturn,
  batteriesToConsumers,
  producersToConsumers,
  consumers,
  dhw,
  pastDhw,
  adsorption,
  bypass,
} = usePcmFlows();
</script>

<template>
  <LayerFilter :filter="LayerFilterOption.Flows">
    <FlowCircuit
      :flowing="flowing"
      :rate="rate"
    >
      <g
        class="stroke-current [&_circle]:fill-current [&_circle]:stroke-none"
        :class="colour"
      >
        <FlowPath :open="producersSupply">
          <path d="M108.76 276.43L108.76 2.66L380.58 2.66" />
          <path d="M406.63 866.31C393.42 866.42 121.98 866.31 108.77 866.31L108.76 543.98" />
          <circle
            cx="108.73"
            cy="276.32"
            r="2.75"
          />
          <circle
            cx="380.58"
            cy="2.75"
            r="2.75"
          />
          <circle
            cx="108.7"
            cy="544.12"
            r="2.75"
          />
        </FlowPath>
        <FlowPath :open="pvtSupplies">
          <path d="M0.5 298.82L0.5 276.32L108.73 276.32" />
          <path d="M108.73 544.1L0.5 544.1L0.5 521.4" />
        </FlowPath>
        <FlowPath :open="thrustersSupply">
          <path d="M216.95 298.99L216.95 276.32L108.73 276.32" />
          <path d="M108.73 544.1L216.95 544.1L216.95 521.22" />
        </FlowPath>

        <FlowPath :open="toBatteries">
          <path d="M380.58 2.66L380.58 67.53" />
        </FlowPath>
        <FlowPath :open="recirculates">
          <path d="M406.22 866.31L406.22 849.01L329.01 848.52L329.01 67.53L380.58 67.53" />
          <circle
            cx="406.2"
            cy="849.21"
            r="2.75"
          />
          <circle
            cx="380.51"
            cy="67.96"
            r="2.75"
          />
        </FlowPath>

        <FlowPath :open="batteries">
          <path d="M380.58 67.53L380.58 88.51" />
          <path d="M406.07 777.82L406.11 798.05" />
        </FlowPath>
        <FlowPath :open="batteries2To4">
          <path d="M380.58 88.51L380.58 237.56" />
        </FlowPath>
        <FlowPath :open="batteries3To4">
          <path d="M380.58 237.56L380.58 434.22" />
        </FlowPath>
        <FlowPath :open="batteries1To2">
          <path
            d="M406.23 382.32L406.23 429.37C408.99 429.37 411.26 431.39 411.26 433.88C411.26 436.36 408.99 438.38 406.23 438.38L406.23 580.72"
          />
        </FlowPath>
        <FlowPath :open="batteries1To3">
          <path
            d="M406.23 580.72L406.23 625.12C408.99 625.12 411.2 627.13 411.2 629.61C411.2 632.1 408.99 634.11 406.23 634.11L406.22 777.56"
          />
        </FlowPath>

        <FlowPath :open="battery1">
          <path d="M380.3 88.52L624.73 88.52L624.73 41.33L660.38 41.33" />
          <path
            d="M660.38 101.46L648.32 101.46L648.32 174.93L406.23 174.93L406.23 232.44C408.99 232.44 411.22 234.43 411.22 236.92C411.22 239.4 408.99 241.41 406.23 241.41L406.23 383.85"
          />
          <circle
            cx="380.51"
            cy="88.47"
            r="2.75"
          />
        </FlowPath>
        <FlowPath :open="battery2">
          <path
            d="M624.73 237.52L660.38 237.52M624.73 237.52L624.73 324.29L660.85 324.29M380.07 237.52L624.73 237.52"
          />
          <path
            d="M660.86 384.02L646.83 384.02M660.89 297.94L646.83 297.94L646.83 318.91C649.59 318.91 651.87 320.9 651.87 323.38C651.87 325.87 649.59 327.89 646.83 327.89L646.83 384.02M646.83 384.02L406.23 384.02"
          />
          <circle
            cx="380.51"
            cy="237.5"
            r="2.75"
          />
          <circle
            cx="624.78"
            cy="237.52"
            r="2.75"
          />
          <circle
            cx="406.2"
            cy="383.85"
            r="2.75"
          />
          <circle
            cx="646.68"
            cy="384.05"
            r="2.75"
          />
        </FlowPath>
        <FlowPath :open="battery3">
          <path
            d="M380.13 434.04L624.73 434.04M624.73 434.04L660.86 434.04M624.73 434.04L624.73 520.32L660.85 520.32"
          />
          <path
            d="M646.68 580.72L406.23 580.72M660.38 580.72L646.68 580.72M660.86 494L646.68 494L646.68 515.37C649.44 515.37 651.73 517.38 651.73 519.87C651.73 522.35 649.44 524.37 646.68 524.37L646.68 580.72"
          />
          <circle
            cx="380.51"
            cy="433.94"
            r="2.75"
          />
          <circle
            cx="624.78"
            cy="433.97"
            r="2.75"
          />
          <circle
            cx="406.2"
            cy="580.74"
            r="2.75"
          />
          <circle
            cx="646.68"
            cy="580.45"
            r="2.75"
          />
        </FlowPath>
        <FlowPath :open="battery4">
          <path
            d="M624.73 630.88L624.73 717.32L660.86 717.32M624.73 630.88L661.46 630.88M380.58 434.22L380.58 630.88L624.73 630.88"
          />
          <path
            d="M660.86 691.18L646.87 691.18L646.83 712.69C649.59 712.69 651.84 714.69 651.84 717.18C651.84 719.67 649.58 721.68 646.82 721.68L646.72 777.33M646.72 777.33L406.07 777.82M660.86 777.33L646.72 777.33"
          />
          <circle
            cx="624.78"
            cy="630.81"
            r="2.75"
          />
          <circle
            cx="406.2"
            cy="777.45"
            r="2.75"
          />
          <circle
            cx="646.68"
            cy="777.26"
            r="2.75"
          />
        </FlowPath>

        <!-- The line below 1062-02 takes the batteries' return down to the producers, or the
             consumers' return up to the pump while recirculating (drawn with the recirculation). -->
        <FlowPath :open="batteriesToProducers">
          <path d="M406.11 798.05L406.22 849.01L406.22 866.31" />
        </FlowPath>
        <FlowPath :open="sharedReturn">
          <circle
            cx="406.16"
            cy="866.2"
            r="2.75"
          />
        </FlowPath>
        <FlowPath :open="batteriesToConsumers">
          <path d="M406.22 798.09L1016.55 798.09L1016.55 3.26" />
          <circle
            cx="406.2"
            cy="798.05"
            r="2.75"
          />
          <circle
            cx="1016.53"
            cy="3.12"
            r="2.75"
          />
        </FlowPath>
        <FlowPath :open="producersToConsumers">
          <path d="M380.58 2.66L1016.6 2.66" />
        </FlowPath>

        <FlowPath :open="consumers">
          <path d="M1016.6 2.69L1136.12 2.7" />
          <path d="M1136.12 866.31L406.61 866.31" />
        </FlowPath>
        <FlowPath :open="dhw">
          <path d="M1136.12 2.7L1136.12 866.31" />
          <circle
            cx="1136.13"
            cy="3.12"
            r="2.75"
          />
          <circle
            cx="1136.13"
            cy="866.46"
            r="2.75"
          />
        </FlowPath>
        <FlowPath :open="pastDhw">
          <path d="M1136.12 2.7L1260.42 2.66" />
          <path d="M1260.42 866.31C1260.42 866.31 1184.66 866.31 1136.12 866.31" />
        </FlowPath>
        <FlowPath :open="adsorption">
          <path d="M1260.42 2.66L1260.42 866.31" />
          <circle
            cx="1260.37"
            cy="3.12"
            r="2.75"
          />
          <circle
            cx="1260.37"
            cy="866.46"
            r="2.75"
          />
        </FlowPath>
        <FlowPath :open="bypass">
          <path d="M1260.42 2.66L1382.83 2.66L1383.09 866.31L1260.42 866.31" />
        </FlowPath>
      </g>
    </FlowCircuit>
  </LayerFilter>
</template>

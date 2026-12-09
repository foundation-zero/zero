<script setup lang="ts">
import { FlowCircuit, FlowPath } from "../../../components/flow";
import { LayerFilterOption } from "../../../components/layer-filter/layer-filter.provider";
import LayerFilter from "../../../components/layer-filter/LayerFilter.vue";
import { useThrustersFlows } from "../thrusters.utils";

/**
 * FIGMA_URL: https://www.figma.com/design/DDNAUHsV56fQMTh3Ej76gL/App-screens---On-board-monitoring?node-id=9162-78184
 *
 * The Figma flows sit 1.6 px right of and 0.23 px above this mimic's pipes; the paths are moved
 * onto the pipes.
 */

const {
  flowing,
  circuitColour,
  pump1On,
  pump2On,
  aftFlowing,
  fwdFlowing,
  aftRecirculates,
  fwdRecirculates,
  recirculates,
  aftToPcm,
  fwdToPcm,
  toPcm,
  recovers,
  throughPcm,
  mixes,
  bypassOpen,
  exchangerOpen,
} = useThrustersFlows();
</script>

<template>
  <LayerFilter :filter="LayerFilterOption.Flows">
    <FlowCircuit :flowing="flowing">
      <g :class="circuitColour">
        <path d="M534.8 585.23L385.22 585.23" />
        <path d="M939.22 585.23L939.22 260.18M802.96 585.23L939.22 585.23" />
        <path d="M777.48 259.9L939.34 259.9" />
        <path d="M564.79 259.9L595.93 259.9" />

        <FlowPath :open="pump1On">
          <path d="M802.88 585.23L802.88 539.61L534.92 539.61L534.93 584.91" />
        </FlowPath>
        <FlowPath :open="pump2On">
          <path d="M802.88 585.3L802.88 630.92L534.92 630.92L534.93 585.62" />
        </FlowPath>

        <FlowPath :open="aftFlowing">
          <path
            d="M174.18 316.74L385.22 316.74L385.22 462.83C382.46 462.83 380.22 464.85 380.22 467.33C380.22 469.82 382.46 471.83 385.22 471.83L385.22 585.23"
          />
          <path d="M174.19 211L436.93 211" />
        </FlowPath>
        <FlowPath :open="fwdFlowing">
          <path d="M385.22 585.23L174.35 585.23" />
          <path d="M432.34 467.32L174.35 467.32" />
        </FlowPath>

        <FlowPath :open="aftRecirculates">
          <path d="M432.2 259.81L432.2 220.42" />
        </FlowPath>
        <FlowPath :open="fwdRecirculates">
          <path d="M432.19 467.42L432.2 259.68" />
        </FlowPath>
        <FlowPath :open="recirculates">
          <path
            d="M564.79 259.9L485.29 259.9C485.29 257.14 483.27 254.82 480.79 254.82C478.3 254.82 476.3 257.08 476.3 259.84L432.2 259.68"
          />
        </FlowPath>

        <FlowPath :open="aftToPcm">
          <path d="M436.69 210.99L481.07 210.99L481.07 467.24" />
        </FlowPath>
        <FlowPath :open="fwdToPcm">
          <path d="M432.65 467.23L481.08 467.23" />
        </FlowPath>
        <FlowPath :open="toPcm">
          <path d="M481.08 467.23L711.59 467.23" />
        </FlowPath>
        <FlowPath :open="throughPcm">
          <path
            d="M1000.49 467.23L943.4 467.23C943.4 464.47 941.39 462.23 938.9 462.23C936.41 462.23 934.4 464.47 934.4 467.23L711.59 467.23"
          />
          <path
            d="M1002.28 363.23L943.4 363.23C943.4 360.57 941.38 358.41 938.9 358.41C936.41 358.41 934.4 360.57 934.4 363.23L711.47 363.22"
          />
        </FlowPath>
        <FlowPath :open="mixes">
          <path d="M711.52 466.98L711.52 363.12" />
        </FlowPath>
        <FlowPath :open="recovers">
          <path d="M711.47 363.22L564.69 363.22L564.69 259.9" />
        </FlowPath>

        <FlowPath :open="bypassOpen">
          <path d="M595.93 259.9L777.41 259.9" />
        </FlowPath>
      </g>

      <FlowPath :open="exchangerOpen">
        <path
          class="stroke-flows-use-low"
          d="M777.42 259.64L777.4 170.08L595.9 170.08L595.9 259.55"
        />
      </FlowPath>
    </FlowCircuit>
  </LayerFilter>
</template>

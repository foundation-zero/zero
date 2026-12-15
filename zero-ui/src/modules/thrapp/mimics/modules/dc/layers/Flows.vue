<script setup lang="ts">
import { FlowCircuit, FlowPath } from "../../../components/flow";
import { LayerFilterOption } from "../../../components/layer-filter/layer-filter.provider";
import LayerFilter from "../../../components/layer-filter/LayerFilter.vue";
import { useDcFlows } from "../dc.utils";

/** FIGMA_URL: https://www.figma.com/design/DDNAUHsV56fQMTh3Ej76gL/App-screens---On-board-monitoring?node-id=11798-312238 */

const {
  flowing,
  rate,
  aft,
  ugrid,
  fwd,
  ringFlows,
  recovers,
  recirculates,
  bypassesExchanger,
  dumpsHeat,
} = useDcFlows();
</script>

<template>
  <LayerFilter :filter="LayerFilterOption.Flows">
    <FlowCircuit
      :flowing="flowing"
      :rate="rate"
    >
      <FlowPath :open="aft.flowing">
        <path
          :class="aft.supplyColour"
          d="M634.11 198.6L209.78 198.6"
        />
        <path
          :class="aft.returnColour"
          d="M212.92 105.36L634.1 105.36"
        />
      </FlowPath>
      <FlowPath :open="ugrid.flowing">
        <path
          :class="ugrid.supplyColour"
          d="M634.13 411.39L217.63 411.39"
        />
        <path
          :class="ugrid.returnColour"
          d="M217.63 316.7L634.17 316.7"
        />
      </FlowPath>
      <FlowPath :open="fwd.flowing">
        <path
          :class="fwd.supplyColour"
          d="M634.1 641.34L213.7 641.34"
        />
        <path
          :class="fwd.returnColour"
          d="M207.43 548.56L634.17 548.56"
        />
      </FlowPath>

      <g class="stroke-flows-heat-high">
        <FlowPath :open="aft.warmsUp">
          <path d="M634.1 105.47L634.1 198.6" />
        </FlowPath>
        <FlowPath :open="ugrid.warmsUp">
          <path d="M634.1 316.66L634.1 411.48" />
        </FlowPath>
        <FlowPath :open="fwd.warmsUp">
          <path d="M634.1 548.59L634.1 641.3" />
        </FlowPath>
      </g>

      <g class="stroke-flows-use-high">
        <FlowPath :open="aft.toRing">
          <path d="M634.1 105.36L805.31 105.36L805.31 316.7" />
        </FlowPath>
        <FlowPath :open="ugrid.toRing">
          <path d="M634.17 316.7L805.37 316.7" />
        </FlowPath>
        <FlowPath :open="fwd.toRing">
          <path
            d="M634.17 548.56L805.31 548.56L805.31 415.89C808.07 415.89 810.37 413.85 810.37 411.36C810.37 408.88 808.07 406.87 805.31 406.87L805.31 316.7"
          />
        </FlowPath>
        <FlowPath :open="ringFlows">
          <path d="M805.37 316.7L1105.22 316.7" />
        </FlowPath>
        <FlowPath :open="recirculates">
          <path d="M1105.15 316.92L1105.15 411.27" />
        </FlowPath>
        <FlowPath :open="recovers">
          <path d="M1105.22 316.7L1258.13 316.7L1258.13 337.81" />
        </FlowPath>
      </g>

      <g class="stroke-flows-use-medium">
        <FlowPath :open="recovers">
          <path d="M1258.2 385.02L1258.2 411.39L1105.26 411.39" />
        </FlowPath>
        <FlowPath :open="ringFlows">
          <path d="M1105.26 411.39L988.54 411.39" />
          <path d="M838.36 411.39L671.5 411.39" />
        </FlowPath>
        <FlowPath :open="bypassesExchanger">
          <path d="M988.54 411.39L838.36 411.39" />
        </FlowPath>
        <FlowPath :open="aft.toRing">
          <path
            d="M671.47 411.38L671.47 321.28C674.23 321.28 676.38 319.26 676.38 316.78C676.38 314.29 674.22 312.3 671.46 312.3L671.46 198.6L634.11 198.6"
          />
        </FlowPath>
        <FlowPath :open="ugrid.toRing">
          <path d="M671.5 411.39L634.13 411.39" />
        </FlowPath>
        <FlowPath :open="fwd.toRing">
          <path
            d="M671.47 411.38L671.47 544.13C674.23 544.13 676.41 546.11 676.41 548.6C676.41 551.08 674.23 553.11 671.47 553.11L671.47 641.34L634.1 641.34"
          />
        </FlowPath>
      </g>

      <FlowPath :open="dumpsHeat">
        <path
          class="stroke-flows-fill-medium"
          d="M988.44 411.55L988.44 502.42L838.26 502.35L838.26 411.48"
        />
      </FlowPath>
    </FlowCircuit>
  </LayerFilter>
</template>

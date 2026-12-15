<script setup lang="ts">
import { FlowCircuit, FlowPath } from "../../../components/flow";
import { LayerFilterOption } from "../../../components/layer-filter/layer-filter.provider";
import LayerFilter from "../../../components/layer-filter/LayerFilter.vue";
import { usePvtFlows } from "../pvt.utils";

/**
 * FIGMA_URL: https://www.figma.com/design/DDNAUHsV56fQMTh3Ej76gL/App-screens---On-board-monitoring?node-id=9162-79520
 *
 * The Figma flows sit 58 px right of and 12 px above this mimic's pipes; the paths are moved onto
 * the pipes.
 */

const {
  fwd,
  aft,
  owners,
  flowing,
  rate,
  recovers,
  aftOrOwnersRecover,
  fwdOrAftRecover,
  pastExchanger,
  throughExchanger,
} = usePvtFlows();
</script>

<template>
  <LayerFilter :filter="LayerFilterOption.Flows">
    <FlowCircuit
      :flowing="flowing"
      :rate="rate"
    >
      <FlowPath :open="fwd.flowing">
        <path
          :class="fwd.returnColour"
          d="M233 116.97L675.69 116.97"
        />
        <path
          :class="fwd.supplyColour"
          d="M675.03 220.3L233 220.3"
        />
      </FlowPath>
      <FlowPath :open="aft.flowing">
        <path
          :class="aft.returnColour"
          d="M233 324.88L675.65 324.88"
        />
        <path
          :class="aft.supplyColour"
          d="M675.72 416.92L233 416.92"
        />
      </FlowPath>
      <FlowPath :open="owners.flowing">
        <path
          :class="owners.returnColour"
          d="M233 533.98L675.06 533.98"
        />
        <path
          :class="owners.supplyColour"
          d="M675.08 640.15L233 640.15"
        />
      </FlowPath>

      <g class="stroke-flows-heat-low">
        <FlowPath :open="fwd.recirculates">
          <path d="M675.63 116.93L675.63 220.26" />
        </FlowPath>
        <FlowPath :open="aft.recirculates">
          <path d="M675.03 324.88L675.03 416.92" />
        </FlowPath>
        <FlowPath :open="owners.recirculates">
          <path d="M675.05 534L675.05 639.92" />
        </FlowPath>
      </g>

      <g class="stroke-flows-use-medium">
        <FlowPath :open="fwd.recovers">
          <path d="M675.69 116.97L794.13 116.97" />
        </FlowPath>
        <FlowPath :open="aft.recovers">
          <path d="M675.66 324.88L794.14 324.88" />
        </FlowPath>
        <FlowPath :open="owners.recovers">
          <path d="M675.06 533.98L794.12 533.98L794.12 324.89" />
        </FlowPath>
        <FlowPath :open="aftOrOwnersRecover">
          <path d="M794.13 324.89L794.13 116.47" />
        </FlowPath>
        <FlowPath :open="recovers">
          <path d="M794.13 116.97L885.53 116.97" />
        </FlowPath>
      </g>

      <g class="stroke-flows-use-low">
        <FlowPath :open="recovers">
          <path d="M983.26 223.63L983.26 327.28" />
          <path d="M983.26 532.85L983.26 640.16L818.78 640.16" />
        </FlowPath>
        <FlowPath :open="pastExchanger">
          <path d="M983.26 327.28L983.26 532.85" />
        </FlowPath>
        <FlowPath :open="fwdOrAftRecover">
          <path d="M818.76 640.16L818.76 416.92" />
        </FlowPath>
        <FlowPath :open="fwd.recovers">
          <path
            d="M818.75 416.92L818.75 220.3L798.41 220.3C798.41 217.54 796.39 215.83 793.9 215.83C791.42 215.83 789.43 217.54 789.43 220.3L675.03 220.3"
          />
        </FlowPath>
        <FlowPath :open="aft.recovers">
          <path
            d="M818.79 416.92L798.44 416.92C798.44 414.16 796.39 412.4 793.9 412.4C791.42 412.4 789.4 414.16 789.4 416.92L675.72 416.92"
          />
        </FlowPath>
        <FlowPath :open="owners.recovers">
          <path d="M818.77 640.16L675.08 640.15" />
        </FlowPath>
      </g>

      <FlowPath :open="throughExchanger">
        <path
          class="stroke-flows-fill-low"
          d="M983.13 327.25L1060.5 327.25L1060.5 532.85L983.13 532.84"
        />
      </FlowPath>
    </FlowCircuit>
  </LayerFilter>
</template>

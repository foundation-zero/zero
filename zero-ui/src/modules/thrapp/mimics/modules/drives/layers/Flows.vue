<script setup lang="ts">
import { FlowCircuit, FlowPath } from "../../../components/flow";
import { LayerFilterOption } from "../../../components/layer-filter/layer-filter.provider";
import LayerFilter from "../../../components/layer-filter/LayerFilter.vue";
import { useDrivesFlows } from "../drives.utils";

/**
 * FIGMA_URL: https://www.figma.com/design/DDNAUHsV56fQMTh3Ej76gL/App-screens---On-board-monitoring?node-id=11798-569403
 */

const {
  flowing,
  rate,
  pump1On,
  pump2On,
  heatDumpBypassed,
  dumpsHeat,
  aftOrShorepower,
  shorepower,
  aft,
  aft1,
  aft2,
  fwd,
  fwd1,
  fwd2,
  propulsion,
  recovers,
  recoveryBypassed,
} = useDrivesFlows();
</script>

<template>
  <LayerFilter :filter="LayerFilterOption.Flows">
    <FlowCircuit
      :flowing="flowing"
      :rate="rate"
    >
      <g class="stroke-flows-use-high">
        <path d="M1667.02 464.92L1667.02 677.2L1528.96 677.2" />
        <path d="M1278.65 612.23L1214.34 612.23" />
        <path d="M1056.98 612.23L940.97 612.23" />
        <path d="M1009.62 363.36L1216.86 363.36" />
        <g class="fill-flows-use-high">
          <circle
            cx="1529.06"
            cy="677.34"
            r="2.5"
          />
          <circle
            cx="1278.46"
            cy="612.32"
            r="2.5"
          />
          <circle
            cx="1214.41"
            cy="612.32"
            r="2.5"
          />
          <circle
            cx="940.96"
            cy="612.32"
            r="2.5"
          />
          <circle
            cx="1009.56"
            cy="363.4"
            r="2.5"
          />
          <circle
            cx="1216.78"
            cy="363.31"
            r="2.5"
          />
        </g>

        <FlowPath :open="pump1On">
          <path d="M1528.96 677.2L1528.96 612.23L1278.65 612.23" />
        </FlowPath>
        <FlowPath :open="pump2On">
          <path d="M1529.07 677.32L1529.07 743.9L1278.57 743.95L1278.57 612.3" />
        </FlowPath>
        <FlowPath :open="heatDumpBypassed">
          <path d="M1214.34 612.23L1056.98 612.23" />
        </FlowPath>

        <FlowPath :open="aftOrShorepower">
          <path d="M940.93 612.23L940.93 403.3" />
          <circle
            class="fill-flows-use-high"
            cx="940.96"
            cy="403.31"
            r="2.5"
          />
        </FlowPath>
        <FlowPath :open="shorepower">
          <path d="M940.93 403.3L940.93 231.36" />
          <path d="M1009.55 234.92L1009.55 363.38" />
        </FlowPath>

        <FlowPath :open="aft">
          <path
            d="M940.15 403.35L858.61 403.35C858.61 400.59 856.58 398.27 854.1 398.27C851.61 398.27 849.61 400.59 849.61 403.35L385.36 403.35"
          />
          <path d="M471.2 86.74L854.15 86.74L854.15 363.24" />
          <g class="fill-flows-use-high">
            <circle
              cx="385.37"
              cy="403.39"
              r="2.5"
            />
            <circle
              cx="470.92"
              cy="86.75"
              r="2.5"
            />
          </g>
        </FlowPath>
        <FlowPath :open="aft1">
          <path d="M385.36 403.35L219.37 403.35" />
          <path d="M222.89 277.65L471.05 277.65L471.05 86.64" />
        </FlowPath>
        <FlowPath :open="aft2">
          <path
            d="M385.36 403.35L385.36 281.7C388.12 281.7 390.47 279.62 390.47 277.14C390.47 274.65 388.12 272.61 385.36 272.61L385.36 184.09L222.89 184.09"
          />
          <path d="M221.81 86.74L471.2 86.74" />
        </FlowPath>

        <FlowPath :open="fwd">
          <path d="M940.93 612.29L940.93 844.6L385.56 844.6" />
          <path d="M497.88 521.81L854.15 521.81L854.15 363.24" />
          <circle
            class="fill-flows-use-high"
            cx="497.92"
            cy="521.78"
            r="2.5"
          />
        </FlowPath>
        <FlowPath :open="fwd1">
          <path d="M385.56 844.6L217.84 844.6" />
          <path d="M217.6 733.43L497.78 733.43L497.78 521.49" />
        </FlowPath>
        <FlowPath :open="fwd2">
          <path
            d="M385.51 844.61L385.51 738.01C388.27 738.01 390.54 735.96 390.54 733.47C390.54 730.99 388.27 729 385.51 729L385.51 635.56L219.82 635.56"
          />
          <path d="M217.84 521.81L497.88 521.81" />
        </FlowPath>

        <FlowPath :open="propulsion">
          <path
            d="M854.41 363.36L936.52 363.36C936.52 360.59 938.47 358.25 940.96 358.25C943.44 358.25 945.48 360.59 945.48 363.36L1009.62 363.36"
          />
          <circle
            class="fill-flows-use-high"
            cx="854.14"
            cy="363.32"
            r="2.5"
          />
        </FlowPath>

        <FlowPath :open="recoveryBypassed">
          <path d="M1216.79 363.76L1216.79 464.89L1666.98 464.89" />
        </FlowPath>
      </g>

      <FlowPath :open="recovers">
        <path
          class="stroke-flows-heat-high"
          d="M1216.86 363.36L1667.02 363.36L1667.02 464.92"
        />
      </FlowPath>
      <FlowPath :open="dumpsHeat">
        <path
          class="stroke-flows-fill-medium"
          d="M1214.29 612.17L1214.29 697.98L1056.93 697.98L1056.93 612.45"
        />
      </FlowPath>
    </FlowCircuit>

    <!-- The connecting circuits belong to DHW and seawater, so they show while this circuit gives
         them heat, without its pulse. -->
    <g
      class="stroke-flows-connecting"
      stroke-dasharray="2 2"
    >
      <FlowPath :open="recovers">
        <path d="M1434.89 331.41L1469.07 331.41L1469.07 192.04" />
        <path d="M1389.18 331.41L1355 331.41L1355 192.04" />
      </FlowPath>
      <FlowPath :open="flowing && dumpsHeat">
        <path d="M1150.35 740.59L1150.35 785.25" />
        <path d="M1118.01 740.32L1118.01 785.25" />
      </FlowPath>
    </g>
  </LayerFilter>
</template>

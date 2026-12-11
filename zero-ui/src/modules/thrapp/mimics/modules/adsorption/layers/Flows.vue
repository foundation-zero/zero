<script setup lang="ts">
import { FlowCircuit, FlowPath } from "../../../components/flow";
import { LayerFilterOption } from "../../../components/layer-filter/layer-filter.provider";
import LayerFilter from "../../../components/layer-filter/LayerFilter.vue";
import { useAdsorptionFlows } from "../adsorption.utils";

/**
 * FIGMA_URL: https://www.figma.com/design/DDNAUHsV56fQMTh3Ej76gL/App-screens---On-board-monitoring?node-id=11813-67203
 *
 * The paths lie on this mimic's pipes. The dashed lines on the far side of the exchangers repeat
 * the dashes of their pipes, which differ in length from line to line.
 */

const {
  hotFlowing,
  hotRate,
  hotColour,
  throughHotExchanger,
  hotBypassOpen,
  wasteFlowing,
  wasteRate,
  wasteColour,
  throughDhwExchanger,
  wasteBypassOpen,
  seawaterBypassOpen,
  seawaterOpen,
  coolingFlowing,
  coolingRate,
} = useAdsorptionFlows();
</script>

<template>
  <LayerFilter :filter="LayerFilterOption.Flows">
    <FlowCircuit
      :flowing="hotFlowing"
      :rate="hotRate"
    >
      <!-- A circuit's colour is its text colour, so that its junction dots take it too. -->
      <g
        class="stroke-current"
        :class="hotColour"
      >
        <path d="M1078.16 153.07L1377.33 153.07" />
        <path d="M1377.48 262.5L1077.89 262.97" />

        <FlowPath :open="throughHotExchanger">
          <path d="M1377.33 153.07L1520.26 153.07L1520.26 186.1" />
          <path d="M1520.09 215.43L1520.09 262.28L1377.48 262.5" />
        </FlowPath>
        <FlowPath :open="hotBypassOpen">
          <path d="M1377.33 153.19L1377.33 262.5" />
          <circle
            cx="1377.34"
            cy="153.02"
            r="2.5"
            class="fill-current stroke-none"
          />
          <circle
            cx="1377.34"
            cy="262.47"
            r="2.5"
            class="fill-current stroke-none"
          />
        </FlowPath>
      </g>

      <FlowPath :open="throughHotExchanger">
        <g class="stroke-flows-heat-medium">
          <path
            d="M1552.67 178V62.73H1667.32"
            stroke-dasharray="2 2"
          />
          <path
            d="M1552.41 231V241.83H1667.76V174"
            stroke-dasharray="2 2"
          />
        </g>
      </FlowPath>
    </FlowCircuit>

    <FlowCircuit
      :flowing="wasteFlowing"
      :rate="wasteRate"
    >
      <g
        class="stroke-current"
        :class="wasteColour"
      >
        <path d="M782.72 287.48L247.52 287.48" />
        <path d="M247.52 397.48L367.72 397.48" />
        <path d="M566.76 397.48L782.72 397.48" />

        <FlowPath :open="throughDhwExchanger">
          <path d="M247.52 287.48L69.54 287.48L69.54 318.01" />
          <path d="M69.54 366.01L69.54 397.48L247.52 397.48" />
        </FlowPath>
        <FlowPath :open="wasteBypassOpen">
          <path d="M247.52 287.48L247.52 397.48" />
          <circle
            cx="247.55"
            cy="287.46"
            r="2.5"
            class="fill-current stroke-none"
          />
          <circle
            cx="247.55"
            cy="397.54"
            r="2.5"
            class="fill-current stroke-none"
          />
        </FlowPath>
        <FlowPath :open="seawaterBypassOpen">
          <path d="M367.72 397.48L566.76 397.48" />
        </FlowPath>
      </g>

      <FlowPath :open="throughDhwExchanger">
        <g class="stroke-flows-use-arrow">
          <path
            d="M36.754 169.83V318.24"
            stroke-dasharray="2.006"
            stroke-dashoffset="1.003"
          />
          <path
            d="M16.501 173.712V374.446"
            stroke-dasharray="2.007"
            stroke-dashoffset="1.004"
          />
          <path
            d="M16.501 374.446H37.048"
            stroke-dasharray="2.055"
            stroke-dashoffset="1.027"
          />
          <path
            d="M37.048 320.767V374.446"
            stroke-dasharray="2.065"
            stroke-dashoffset="1.032"
          />
        </g>
      </FlowPath>

      <FlowPath :open="seawaterOpen">
        <g class="stroke-current text-flows-fill-medium">
          <path d="M367.65 397.52L367.65 485.1L566.76 485.1L566.76 397.47" />
          <circle
            cx="367.72"
            cy="397.46"
            r="2.5"
            class="fill-current stroke-none"
          />
          <circle
            cx="566.73"
            cy="397.46"
            r="2.5"
            class="fill-current stroke-none"
          />
          <path
            d="M483.418 500.743V563.759"
            stroke-dasharray="1.969"
            stroke-dashoffset="0.985"
          />
          <path
            d="M450.984 500.329V561.878"
            stroke-dasharray="2.052"
            stroke-dashoffset="1.026"
          />
        </g>
      </FlowPath>
    </FlowCircuit>

    <FlowCircuit
      :flowing="coolingFlowing"
      :rate="coolingRate"
    >
      <g class="stroke-cooling-medium">
        <path d="M1077.62 422.12L1290.6 423.29L1290.6 499" />
        <path d="M1276.44 610.84L1175.81 610.84L1175.81 532.2L1076.42 532.2" />
      </g>
    </FlowCircuit>
  </LayerFilter>
</template>

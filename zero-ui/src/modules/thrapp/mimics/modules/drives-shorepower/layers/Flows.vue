<script setup lang="ts">
import { FlowCircuit } from "../../../components/flow";
import { LayerFilterOption } from "../../../components/layer-filter/layer-filter.provider";
import LayerFilter from "../../../components/layer-filter/LayerFilter.vue";
import { useShorepowerFlows } from "../../drives/drives.utils";

// Figma has no flows for this mimic; the stretches follow the pipes. The converters have no flow
// sensor of their own, so all four show while the shore power flow sensor measures water.
const { flowing, rate } = useShorepowerFlows();
</script>

<template>
  <LayerFilter :filter="LayerFilterOption.Flows">
    <FlowCircuit
      :flowing="flowing"
      :rate="rate"
    >
      <g class="stroke-flows-use-high">
        <!-- From the drives circuit to each converter. -->
        <path d="M947.49 400.93H673.25" />
        <path
          d="M673.25 400.93V284.77C676.01 284.77 678.09 282.75 678.09 280.27C678.09 277.78 676.01 275.79 673.25 275.79V187.4H238.63"
        />
        <path d="M673.25 400.93H239.85" />
        <path
          d="M673.25 400.93V483.9C676.01 483.9 678.09 485.88 678.09 488.37C678.09 490.85 676.01 492.85 673.25 492.85V610.29H238.63"
        />
        <path
          d="M673.25 610.29V681.24C676.01 681.24 678.16 683.24 678.16 685.72C678.16 688.21 676.01 690.26 673.25 690.26V806.57H238.63"
        />

        <!-- From each converter back to the drives circuit. -->
        <path d="M238.94 66.41H748.29V280.33" />
        <path d="M238.94 280.33H748.29" />
        <path d="M238.94 488.35H748.29" />
        <path d="M236.42 685.88L748.46 685.11V488.35" />
        <path
          d="M748.46 488.35V405.29C751.25 405.29 753.36 403.26 753.36 400.75C753.36 398.24 751.25 396.21 748.46 396.21V280.33"
        />
        <path d="M748.29 280.33H944.57" />
      </g>
    </FlowCircuit>
  </LayerFilter>
</template>

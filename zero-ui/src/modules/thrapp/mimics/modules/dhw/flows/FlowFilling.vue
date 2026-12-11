<script setup lang="ts">
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import {
  FlowCircuit,
  FlowPath,
  useFlowing,
  useFlowRate,
  useValveOpen,
} from "../../../components/flow";
import { getField } from "../../../providers";
import BaseFilling from "./BaseFilling.vue";
import FillingLT1 from "./FillingLT1.vue";
import FillingLT2 from "./FillingLT2.vue";
import Tank1Filling from "./Tank1Filling.vue";
import Tank2Filling from "./Tank2Filling.vue";
import Tank3Filling from "./Tank3Filling.vue";

const flows = [
  getField(SensorComponentType.Flow, "dhw", "dhwFlowDc"),
  getField(SensorComponentType.Flow, "dhw", "dhwFlowDrives"),
];
const flowing = useFlowing(flows);
const rate = useFlowRate(flows);
const tank1Open = useValveOpen(getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank1Inlet"));
const tank2Open = useValveOpen(getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank2Inlet"));
const tank3Open = useValveOpen(getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank3Inlet"));
const anyTankOpen = computed(() => tank1Open.value || tank2Open.value || tank3Open.value);
const lowTemperature1Open = useValveOpen(
  getField(SensorComponentType.Valve, "dhw", "dhwFlowcontrolDc"),
);
const lowTemperature2Open = useValveOpen(
  getField(SensorComponentType.Valve, "dhw", "dhwFlowcontrolDrives"),
);
</script>

<template>
  <FlowCircuit
    :flowing="flowing"
    :rate="rate"
  >
    <FlowPath :open="anyTankOpen">
      <BaseFilling
        x="373"
        y="286"
      />
    </FlowPath>

    <FlowPath :open="lowTemperature1Open">
      <FillingLT1
        y="487"
        x="373"
      />
    </FlowPath>

    <FlowPath :open="lowTemperature2Open">
      <FillingLT2
        y="493"
        x="378"
      />
    </FlowPath>

    <FlowPath :open="tank1Open">
      <Tank1Filling
        x="377.5"
        y="146"
      />
    </FlowPath>

    <FlowPath :open="tank2Open">
      <Tank2Filling
        x="378"
        y="145"
      />
    </FlowPath>

    <FlowPath :open="tank3Open">
      <Tank3Filling
        x="378"
        y="145"
      />
    </FlowPath>
  </FlowCircuit>
</template>

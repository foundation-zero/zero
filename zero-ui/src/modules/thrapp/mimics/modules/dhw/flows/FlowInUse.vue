<script setup lang="ts">
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import {
  FlowCircuit,
  FlowPath,
  useFlowing,
  useFlowRate,
  useValveOpen,
} from "../../../components/flow";
import { getField } from "../../../providers";
import Tank1InUse from "./Tank1InUse.vue";
import Tank2InUse from "./Tank2InUse.vue";
import Tank3InUse from "./Tank3InUse.vue";

const flows = [getField(SensorComponentType.FlowOnly, "freshWaterHot", "hotFlowFromTank")];
const flowing = useFlowing(flows);
const rate = useFlowRate(flows);
const tank1Open = useValveOpen(getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank1Outlet"));
const tank2Open = useValveOpen(getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank2Outlet"));
const tank3Open = useValveOpen(getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank3Outlet"));
</script>

<template>
  <FlowCircuit
    :flowing="flowing"
    :rate="rate"
  >
    <FlowPath :open="tank1Open">
      <Tank1InUse
        x="538"
        y="143"
      />
    </FlowPath>

    <FlowPath :open="tank2Open">
      <Tank2InUse
        y="145"
        x="890"
      />
    </FlowPath>

    <FlowPath :open="tank3Open">
      <Tank3InUse
        y="143.5"
        x="1231"
      />
    </FlowPath>
  </FlowCircuit>
</template>

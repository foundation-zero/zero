<script setup lang="ts">
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { FlowCircuit, FlowPath, useFlowing, useValveOpen } from "../../../components/flow";
import { getField } from "../../../providers";
import BaseBoosting from "./BaseBoosting.vue";
import BoostHeatpump from "./BoostHeatpump.vue";
import BoostHT from "./BoostHT.vue";
import BoostLT from "./BoostLT.vue";
import Tank1Boosting from "./Tank1Boosting.vue";
import Tank2Boosting from "./Tank2Boosting.vue";
import Tank3Boosting from "./Tank3Boosting.vue";

const flowing = useFlowing([getField(SensorComponentType.Flow, "dhw", "dhwFlowBoosting")]);
const tank1Open = useValveOpen(
  getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank1BoostingSupply"),
);
const tank2Open = useValveOpen(
  getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank2BoostingSupply"),
);
const tank3Open = useValveOpen(
  getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank3BoostingSupply"),
);
const heatpumpOpen = useValveOpen(getField(SensorComponentType.Valve, "dhw", "dhwSwitchHeatpump"));
const highTemperatureOpen = useValveOpen(
  getField(SensorComponentType.Valve, "dhw", "dhwSwitchHighTemperature"),
);
const lowTemperatureOpen = useValveOpen(
  getField(SensorComponentType.Valve, "dhw", "dhwSwitchLowTemperature"),
);
</script>

<template>
  <FlowCircuit :flowing="flowing">
    <BaseBoosting
      x="130"
      y="226"
    />

    <FlowPath :open="tank1Open">
      <Tank1Boosting
        x="430"
        y="144"
      />
    </FlowPath>

    <FlowPath :open="tank2Open">
      <Tank2Boosting
        x="435"
        y="144"
      />
    </FlowPath>

    <FlowPath :open="tank3Open">
      <Tank3Boosting
        x="435"
        y="144"
      />
    </FlowPath>

    <FlowPath :open="heatpumpOpen">
      <BoostHeatpump
        x="129"
        y="537"
      />
    </FlowPath>

    <FlowPath :open="highTemperatureOpen">
      <BoostHT
        x="44"
        y="489"
      />
    </FlowPath>

    <FlowPath :open="lowTemperatureOpen">
      <BoostLT
        x="197"
        y="566"
      />
    </FlowPath>
  </FlowCircuit>
</template>

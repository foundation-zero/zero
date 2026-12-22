<script setup lang="ts">
import { SIMULATION_INPUTS_DEFINITION } from "@/modules/thrsim/lib/simulation-inputs.generated";
import { SimulationComponentType } from "@/modules/thrsim/types";
import { objectEntries } from "@vueuse/core";
import { type Component, computed, toRefs } from "vue";
import { useSimulationStore } from "../stores/simulation";
import BoundaryControl from "./controls/BoundaryControl.vue";
import FlowControl from "./controls/FlowControl.vue";
import HeatSourceControl from "./controls/HeatSourceControl.vue";
import HvacControl from "./controls/HvacControl.vue";
import OverpressureTemperatureControl from "./controls/OverpressureTemperatureControl.vue";
import PcsControl from "./controls/PcsControl.vue";
import TemperatureControl from "./controls/TemperatureControl.vue";
import ThrustersControl from "./controls/ThrustersControl.vue";

// The AMCS mode is set with the advisory switch.
const COMPONENTS: Record<SimulationComponentType, Component | null> = {
  [SimulationComponentType.Thruster]: ThrustersControl,
  [SimulationComponentType.Boundary]: BoundaryControl,
  [SimulationComponentType.Flow]: FlowControl,
  [SimulationComponentType.Temperature]: TemperatureControl,
  [SimulationComponentType.OverpressureTemperature]: OverpressureTemperatureControl,
  [SimulationComponentType.Pcs]: PcsControl,
  [SimulationComponentType.HeatSource]: HeatSourceControl,
  [SimulationComponentType.ActiveHeatSource]: HeatSourceControl,
  [SimulationComponentType.HvacExchanger]: HvacControl,
  [SimulationComponentType.AmcsMode]: null,
  [SimulationComponentType.AdsorptionChiller]: null,
  [SimulationComponentType.Ugrid]: HeatSourceControl,
  [SimulationComponentType.PropulsionDrive]: HeatSourceControl,
};

const { simulationInputs } = toRefs(useSimulationStore());

const controls = computed(() =>
  objectEntries(SIMULATION_INPUTS_DEFINITION).flatMap(([componentName, { componentType }]) => {
    const values = simulationInputs.value?.[componentName];
    const control = COMPONENTS[componentType];
    return values && control ? [{ componentName, componentType, values, control }] : [];
  }),
);
</script>
<template>
  <section class="mb-4 grid gap-6 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4">
    <component
      :is="control"
      v-for="{ componentName, componentType, values, control } in controls"
      :key="componentName"
      :values="values"
      :component-name="componentName"
      :component-type="componentType"
    />
  </section>
</template>

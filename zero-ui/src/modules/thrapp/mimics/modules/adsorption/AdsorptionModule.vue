<script setup lang="ts">
import ActuatedValves from "./layers/ActuatedValves.vue";
import Assets from "./layers/Assets.vue";
import CircuitBoxes from "./layers/CircuitBoxes.vue";
import DirectionArrows from "./layers/DirectionArrows.vue";
import ExpansionTanks from "./layers/ExpansionTanks.vue";
import Flows from "./layers/Flows.vue";
import FlowSensors from "./layers/FlowSensors.vue";
import HeatExchangers from "./layers/HeatExchangers.vue";
import ManualValves from "./layers/ManualValves.vue";
import Pipes from "./layers/Pipes.vue";
import PressureGauges from "./layers/PressureGauges.vue";
import TemperatureSensors from "./layers/TemperatureSensors.vue";
</script>

<template>
  <svg
    viewBox="-20 -15 1888 720"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    aria-hidden="true"
  >
    <Pipes />
    <Flows />
    <DirectionArrows />
    <HeatExchangers />
    <ActuatedValves />
    <ManualValves />
    <ExpansionTanks />
    <PressureGauges />
    <FlowSensors />
    <TemperatureSensors />
    <CircuitBoxes />
    <Assets />
  </svg>
</template>

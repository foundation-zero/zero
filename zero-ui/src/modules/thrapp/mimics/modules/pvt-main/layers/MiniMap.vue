<script setup lang="ts">
import { MimicComponentType } from "@/modules/thrapp/types";
import { BiminiOutline } from "../../../components/bimini-outline";
import { toBiminiStringProps, useOverlayLevels } from "../../../components/mini-map";
import { getTooltipContexts } from "../../../data";
import { PyranometerDotInstance, SolarPanelStringInstance } from "../../../instances";
import { MAIN_BIMINI_STRINGS } from "../layout";

// The top-down view of the main bimini, shaded and labelled as the bimini view says.
const strings = toBiminiStringProps(MAIN_BIMINI_STRINGS);
const levels = useOverlayLevels(strings);

const pyranometers = getTooltipContexts(MimicComponentType.Pyranometer, ["9043", "9044"]);
</script>

<template>
  <g>
    <BiminiOutline />
    <SolarPanelStringInstance
      v-for="(string, index) in strings"
      :key="index"
      v-bind="string"
      :level="levels[string.field]"
    />
    <PyranometerDotInstance
      x="54.41"
      y="386.58"
      v-bind="pyranometers['9043']"
    />
    <PyranometerDotInstance
      x="219.41"
      y="386.58"
      v-bind="pyranometers['9044']"
    />
  </g>
</template>

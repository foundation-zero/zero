<script setup lang="ts">
import { OwnersBiminiOutline } from "../../../components/bimini-outline";
import { toBiminiStringProps, useOverlayLevels } from "../../../components/mini-map";
import { StringLabelSize } from "../../../components/string-label";
import { SolarPanelStringInstance } from "../../../instances";
import { OWNERS_BIMINI_STRINGS } from "../layout";

// The top-down view of the owners bimini, shaded and labelled as the bimini view says. Its strings
// are large enough for labels that show all three values.
const strings = toBiminiStringProps(OWNERS_BIMINI_STRINGS);
const levels = useOverlayLevels(strings);
</script>

<template>
  <g>
    <OwnersBiminiOutline />
    <SolarPanelStringInstance
      v-for="(string, index) in strings"
      :key="index"
      v-bind="string"
      :level="levels[string.field]"
      :label-size="StringLabelSize.Default"
    />
  </g>
</template>

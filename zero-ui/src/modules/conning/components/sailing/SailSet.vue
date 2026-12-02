<script setup lang="ts">
import {
  SailSelector,
  SailSelectorGroup,
  SailSelectorGroupLabel,
  SailSelectorItem,
  SailSelectorPosition,
} from "@common/components/sail-selector";
import { tScoped } from "@common/lib/utils";
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { ConningCardSection, ConningCardSectionTitle } from "../conning-card";
import { SAIL_SET_SOURCES } from "./sailing.consts";
import { isValue, useSailSetGroups } from "./sailing.utils";

/** The sails each position can carry, with the one set on it highlighted. */
const t = tScoped("conning.sailing");

const groups = useSailSetGroups();
</script>

<template>
  <ConningCardSection class="gap-4">
    <ConningCardSectionTitle>{{ t("sailSet") }}</ConningCardSectionTitle>
    <SailSelector variant="compact">
      <SailSelectorGroup
        v-for="{ group, positions } in groups"
        :key="group"
      >
        <SailSelectorGroupLabel>{{ t(`groups.${group}`) }}</SailSelectorGroupLabel>
        <SensorValue
          v-for="{ position, sails } in positions"
          :key="position"
          v-slot="{ value }"
          :source="SAIL_SET_SOURCES[position]"
        >
          <SailSelectorPosition>
            <SailSelectorItem
              v-for="sail in sails"
              :key="sail.id"
              :model-value="isValue(value, sail.id)"
              readonly
            >
              {{ sail.variantName }}
            </SailSelectorItem>
          </SailSelectorPosition>
        </SensorValue>
      </SailSelectorGroup>
    </SailSelector>
  </ConningCardSection>
</template>

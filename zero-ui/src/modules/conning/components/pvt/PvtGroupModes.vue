<script setup lang="ts">
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { tScoped } from "@common/lib/utils";
import { PVT_GROUPS } from "./pvt.consts";

/** The mode of each PVT group, as a pill next to the group's name. */
const t = tScoped("conning.pvt.groups");
</script>

<template>
  <dl class="grid grid-cols-[auto_minmax(0,1fr)] gap-1 text-xs leading-3">
    <template
      v-for="{ group, mode } in PVT_GROUPS"
      :key="group"
    >
      <dt class="text-right text-muted-foreground">{{ t(group) }}</dt>
      <dd class="flex">
        <SensorValue :source="mode">
          <FieldRenderer.PvtModePill class="flex-1" />
        </SensorValue>
      </dd>
    </template>
  </dl>
</template>

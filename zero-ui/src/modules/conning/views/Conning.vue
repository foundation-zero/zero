<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { SectionPlaceholder } from "../components/section-placeholder";

const t = tScoped("conning.sections");
</script>

<template>
  <!-- Designed for the 1920 × 1080 kiosk: the side columns keep their size, the ship takes the rest. -->
  <div class="grid min-h-0 flex-1 grid-cols-[360px_160px_minmax(0,1fr)_160px_360px] gap-4 p-6">
    <SectionPlaceholder :title="t('energy')" />

    <div class="flex flex-col justify-center gap-[100px]">
      <SectionPlaceholder
        :title="t('thrusterFwd')"
        class="h-44"
      />
      <SectionPlaceholder
        :title="t('thrusterAft')"
        class="h-44"
      />
      <SectionPlaceholder
        :title="t('pvt')"
        class="h-23"
      />
    </div>

    <SectionPlaceholder :title="t('ship')" />

    <div class="flex flex-col gap-4">
      <SectionPlaceholder
        :title="t('windAndDirection')"
        class="h-73"
      />
      <SectionPlaceholder
        :title="t('speed')"
        class="h-19"
      />
      <SectionPlaceholder
        :title="t('rudderAngle')"
        class="h-45.5"
      />
      <SectionPlaceholder
        :title="t('heel')"
        class="h-41"
      />
    </div>

    <SectionPlaceholder :title="t('sailing')" />
  </div>
</template>

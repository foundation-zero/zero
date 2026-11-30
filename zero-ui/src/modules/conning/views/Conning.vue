<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import { RiFlashlightLine, RiSailboatLine } from "@remixicon/vue";
import { ConningCard } from "../components/conning-card";
import { ConningPanel } from "../components/conning-panel";
import { SectionPlaceholder } from "../components/section-placeholder";

const t = tScoped("conning.sections");
</script>

<template>
  <!-- Designed for the 1920 × 1080 kiosk: the side columns keep their size, the ship takes the rest. -->
  <div class="grid min-h-0 flex-1 grid-cols-[360px_160px_minmax(0,1fr)_160px_360px] gap-4 p-6">
    <ConningPanel
      :title="t('energy')"
      :icon="RiFlashlightLine"
    />

    <div class="flex flex-col justify-center gap-[100px]">
      <ConningCard
        :title="t('thrusterFwd')"
        class="h-44"
      />
      <ConningCard
        :title="t('thrusterAft')"
        class="h-44"
      />
      <ConningCard
        :title="t('pvt')"
        class="h-23"
      />
    </div>

    <SectionPlaceholder :title="t('ship')" />

    <div class="flex flex-col gap-4">
      <ConningCard
        :title="t('windAndDirection')"
        class="h-73"
      />
      <ConningCard
        :title="t('speed')"
        class="h-19"
      />
      <ConningCard
        :title="t('rudderAngle')"
        class="h-45.5"
      />
      <ConningCard
        :title="t('heel')"
        class="h-40.75"
      />
    </div>

    <ConningPanel
      :title="t('sailing')"
      :icon="RiSailboatLine"
    />
  </div>
</template>

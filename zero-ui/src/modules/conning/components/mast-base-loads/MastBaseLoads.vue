<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { ConningCardSection, ConningCardSectionTitle } from "../conning-card";
import {
  MAST_BASE_LOAD_SOURCES,
  MAST_BASE_LOADS as loads,
  MAST_BOAT as boat,
} from "./mast-base-loads.consts";
import { getArrowHeadPoints } from "./mast-base-loads.utils";

/** The boat from the side, with the load at the foot of each mast as an arrow and a value. */
const t = tScoped("conning.sailing");
</script>

<template>
  <ConningCardSection class="gap-0">
    <ConningCardSectionTitle>{{ t("mastBaseLoads") }}</ConningCardSectionTitle>
    <!-- The drawing is 312 wide as designed, 2 px more than the card's content; it runs into the padding. -->
    <div
      class="relative"
      :style="{ height: `${loads.height}px` }"
    >
      <svg
        :viewBox="`0 0 ${loads.width} ${loads.height}`"
        :width="loads.width"
        :height="loads.height"
        class="stroke-border-subtle absolute top-0 left-0"
        aria-hidden="true"
      >
        <line
          :x2="loads.width"
          y1="0.5"
          y2="0.5"
        />
        <line
          :x2="loads.width"
          :y1="loads.height - 0.5"
          :y2="loads.height - 0.5"
        />
        <g
          :transform="`translate(${loads.boat.x} ${loads.boat.y})`"
          stroke-linejoin="round"
          class="fill-none"
        >
          <path
            v-for="(stroke, index) in boat.strokes"
            :key="index"
            :d="stroke.path"
            :stroke-width="stroke.width"
            class="stroke-brand"
          />
          <path
            :d="boat.spreaders"
            class="fill-brand stroke-none"
          />
          <path
            :d="boat.hull.path"
            :stroke-width="boat.hull.width"
            class="fill-dull stroke-brand"
          />
        </g>
        <line
          :x1="loads.boat.x"
          :x2="loads.width - loads.boat.x"
          :y1="loads.waterline"
          :y2="loads.waterline"
          stroke-width="2"
          class="stroke-brand-dull"
        />
        <g
          v-for="{ mast, x, top, line } in loads.masts"
          :key="mast"
        >
          <line
            :x1="line.from"
            :x2="line.to"
            :y1="top"
            :y2="top"
            stroke-width="0.5"
            stroke-dasharray="4 4"
            class="stroke-disabled-foreground"
          />
          <line
            :x1="x"
            :x2="x"
            :y1="top"
            :y2="loads.waterline - loads.arrowHead.length"
            stroke-width="1.5"
            class="stroke-brand-dull"
          />
          <polygon
            :points="getArrowHeadPoints(x)"
            class="fill-brand-dull stroke-none"
          />
        </g>
      </svg>
      <dl>
        <div
          v-for="{ mast, x } in loads.masts"
          :key="mast"
          class="absolute flex -translate-x-1/2 flex-col-reverse items-center gap-1"
          :style="{ left: `${x}px`, top: `${loads.labels}px` }"
        >
          <dt class="text-foreground text-sm leading-3.5 font-medium">
            {{ t(`groups.${mast}`) }}
          </dt>
          <dd class="text-foreground text-base leading-4 font-semibold">
            <SensorValue :source="MAST_BASE_LOAD_SOURCES[mast]">
              <FieldRenderer.Tonnes />
            </SensorValue>
          </dd>
        </div>
      </dl>
    </div>
  </ConningCardSection>
</template>

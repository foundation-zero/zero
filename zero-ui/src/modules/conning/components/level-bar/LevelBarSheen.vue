<script setup lang="ts">
import type { LevelBarFlow, LevelBarOrientation } from "./level-bar.types";

/**
 * A light band sliding over a fill, towards full while charging and towards empty while
 * discharging; nothing while idle. Put it in a positioned fill that clips it. `subtle` makes it
 * fainter and slower, for a fill much larger than a bar's. `duration` sets how long one slide takes,
 * in seconds, to keep pace with something else that moves.
 */
const props = defineProps<{
  orientation: LevelBarOrientation;
  flow: LevelBarFlow;
  subtle?: boolean;
  duration?: number;
}>();
</script>

<template>
  <div
    v-if="props.flow !== 'idle'"
    :class="[
      'level-bar-sheen',
      `level-bar-sheen--${props.orientation}`,
      `level-bar-sheen--${props.flow}`,
      { 'level-bar-sheen--subtle': props.subtle },
    ]"
    :style="props.duration === undefined ? undefined : { animationDuration: `${props.duration}s` }"
  />
</template>

<style scoped>
/*
 * The band slides over the fill, clipped by it, towards full while charging and towards
 * empty while discharging. It is left out for those who prefer reduced motion.
 */
.level-bar-sheen {
  --level-bar-sheen-light: rgb(255 255 255 / 0.4);
  position: absolute;
  animation: level-bar-sheen 2s linear infinite;
}

.level-bar-sheen--subtle {
  --level-bar-sheen-light: rgb(255 255 255 / 0.15);
  animation-duration: 3s;
}

.level-bar-sheen--horizontal {
  inset-block: 0;
  left: 0;
  width: 50%;
  background: linear-gradient(to right, transparent, var(--level-bar-sheen-light), transparent);
  --level-bar-sheen-from: translateX(-100%);
  --level-bar-sheen-to: translateX(200%);
}

.level-bar-sheen--vertical {
  inset-inline: 0;
  top: 0;
  height: 50%;
  background: linear-gradient(to top, transparent, var(--level-bar-sheen-light), transparent);
  --level-bar-sheen-from: translateY(200%);
  --level-bar-sheen-to: translateY(-100%);
}

.level-bar-sheen--discharging {
  animation-direction: reverse;
}

@keyframes level-bar-sheen {
  from {
    transform: var(--level-bar-sheen-from);
  }
  to {
    transform: var(--level-bar-sheen-to);
  }
}

@media (prefers-reduced-motion: reduce) {
  .level-bar-sheen {
    display: none;
  }
}
</style>

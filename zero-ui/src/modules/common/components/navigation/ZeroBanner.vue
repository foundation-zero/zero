<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { AppLauncher } from "../app-launcher";
import { DarkModeToggle } from "../dark-mode";
import { BANNER_BUTTON_CLASS, ICON_BUTTON_CLASS } from "./navigation.consts";
import TopNavToolbar from "./TopNavToolbar.vue";
import TopNavZero from "./TopNavZero.vue";

/** The dark ZERO banner on top of an app; the default slot replaces its contents. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div :class="cn('zero-banner dark text-foreground flex h-14 items-center', props.class)">
    <slot>
      <TopNavToolbar class="size-full border-0 px-6 md:px-6">
        <template #center>
          <TopNavZero />
        </template>
        <template #right-content>
          <div class="flex items-center gap-4">
            <DarkModeToggle :class="[ICON_BUTTON_CLASS, BANNER_BUTTON_CLASS]" />
            <span
              class="[&_[data-slot=button]]:bg-background/50 [&_[data-slot=button]]:text-brand [&_[data-slot=button]]:rounded-md pointer-coarse:[&_[data-slot=button]]:size-11"
            >
              <AppLauncher />
            </span>
          </div>
        </template>
      </TopNavToolbar>
    </slot>
  </div>
</template>

<style scoped>
/*
 * The banner stays dark in both themes (its `dark` class scopes the dark tokens to it), with an
 * ellipse centred above the bar: 1334 px wide as designed up to 1920 px, then as wide relative to
 * the screen (1334 / 1920), so the buttons at the edges stay in the light part on larger screens.
 */
.zero-banner {
  background:
    radial-gradient(
      max(1334px, 69.48vw) 237px at 50% -63px,
      color-mix(in srgb, var(--color-brand-a-400) 50%, transparent),
      transparent
    ),
    var(--background);
}
</style>

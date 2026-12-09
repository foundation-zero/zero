<script setup lang="ts">
import { TooltipProvider } from "@/components/ui/tooltip";
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { AppLauncher } from "../app-launcher";
import { DarkModeToggle } from "../dark-mode";
import { BANNER_BUTTON_CLASS, ICON_BUTTON_CLASS } from "./navigation.consts";
import ZeroBanner from "./ZeroBanner.vue";

/**
 * The header of an app: the ZERO banner above a bar with the app's logo, navigation and actions.
 * Below the desktop breakpoint the bar collapses into the banner, which then holds the compact
 * menu and the logo; without a menu it keeps the dark mode toggle and app launcher. The default
 * slot goes below both, e.g. for a sub navigation.
 */
const props = defineProps<{
  class?: HTMLAttributes["class"];
  /** Accessible name of the bar, which is a `nav` when the `nav` slot is filled. */
  navLabel?: string;
}>();

const { t } = useI18n();
const route = useRoute();
</script>

<template>
  <TooltipProvider>
    <header :class="cn('relative z-20 shrink-0 bg-background', props.class)">
      <div class="max-desktop:hidden">
        <ZeroBanner />

        <component
          :is="$slots.nav ? 'nav' : 'div'"
          :aria-label="$slots.nav ? (navLabel ?? t('labels.mainNavigation')) : undefined"
          class="flex h-[73px] items-center gap-6 border-b border-border-subtle px-6 font-ui"
        >
          <span class="mr-4 flex">
            <slot name="logo" />
          </span>
          <slot name="nav" />
          <span class="grow" />
          <div class="flex items-center gap-6">
            <slot name="actions" />
          </div>
        </component>
      </div>

      <ZeroBanner
        class="gap-2 desktop:hidden"
        :class="$slots['compact-menu'] ? 'px-2 md:px-4' : 'px-4'"
      >
        <slot name="compact-menu" />
        <slot name="logo" />
        <!-- Without a menu to hold them, the banner keeps its own buttons. -->
        <template v-if="!$slots['compact-menu']">
          <span class="grow" />
          <DarkModeToggle :class="[ICON_BUTTON_CLASS, BANNER_BUTTON_CLASS]" />
          <AppLauncher
            v-if="!route.meta.hideAppSwitcher"
            :class="[ICON_BUTTON_CLASS, BANNER_BUTTON_CLASS]"
          />
        </template>
      </ZeroBanner>

      <slot />
    </header>
  </TooltipProvider>
</template>

<script setup lang="ts">
import type { RouteLocationRaw } from "vue-router";
import TopNavAppLogo from "./TopNavAppLogo.vue";

/** The ZERO logo and app name in an `AppHeader`, linking to the app's home page. */
defineProps<{ to: RouteLocationRaw }>();
</script>

<template>
  <RouterLink
    :to="to"
    class="rounded-sm font-headers outline-none focus-visible:ring-2 focus-visible:ring-brand"
  >
    <TopNavAppLogo
      class="gap-1.5 max-sm:flex"
      suffix-class="text-brand"
    >
      - <slot />
    </TopNavAppLogo>
  </RouterLink>
</template>

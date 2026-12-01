<script setup lang="ts">
import type { RouteLocationRaw } from "vue-router";
import TopNavAppLogo from "./TopNavAppLogo.vue";

/** The ZERO logo and app name in an `AppHeader`, linking to the app's home page. */
defineProps<{ to: RouteLocationRaw }>();
</script>

<template>
  <RouterLink
    :to="to"
    class="focus-visible:ring-brand font-headers rounded-sm outline-none focus-visible:ring-2"
  >
    <TopNavAppLogo
      class="gap-1.5 max-sm:flex"
      suffix-class="text-brand"
    >
      - <slot />
    </TopNavAppLogo>
  </RouterLink>
</template>

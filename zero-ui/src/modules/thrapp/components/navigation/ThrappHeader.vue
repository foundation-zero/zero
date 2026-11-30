<script setup lang="ts">
import { AppHeader } from "@/modules/common/components/navigation";
import { tScoped } from "@/modules/common/lib/utils";
import CompactMenu from "./CompactMenu.vue";
import DocumentationButton from "./DocumentationButton.vue";
import MainNav from "./MainNav.vue";
import ThrappLogo from "./ThrappLogo.vue";

const t = tScoped("thrapp.components.navigation");
</script>

<template>
  <AppHeader :nav-label="t('mainNavigation')">
    <template #logo>
      <ThrappLogo />
    </template>
    <template #nav>
      <MainNav />
    </template>
    <template #actions>
      <DocumentationButton />
    </template>
    <template #compact-menu>
      <CompactMenu />
    </template>

    <slot />
  </AppHeader>
</template>

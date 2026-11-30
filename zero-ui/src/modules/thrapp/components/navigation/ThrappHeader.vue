<script setup lang="ts">
import { TooltipProvider } from "@/components/ui/tooltip";
import { ZeroBanner } from "@/modules/common/components/navigation";
import { tScoped } from "@/modules/common/lib/utils";
import CompactMenu from "./CompactMenu.vue";
import DocumentationButton from "./DocumentationButton.vue";
import MainNav from "./MainNav.vue";
import ThrappLogo from "./ThrappLogo.vue";

const t = tScoped("thrapp.components.navigation");
</script>

<template>
  <TooltipProvider>
    <header class="bg-background relative z-20 shrink-0">
      <div class="max-desktop:hidden">
        <ZeroBanner />

        <nav
          :aria-label="t('mainNavigation')"
          class="border-border-subtle font-ui flex h-[73px] items-center gap-6 border-b px-6"
        >
          <ThrappLogo class="mr-4" />
          <MainNav />
          <span class="grow" />
          <div class="flex items-center gap-6">
            <DocumentationButton />
          </div>
        </nav>
      </div>

      <ZeroBanner class="desktop:hidden gap-2 px-2 md:px-4">
        <CompactMenu />
        <ThrappLogo />
      </ZeroBanner>

      <slot />
    </header>
  </TooltipProvider>
</template>

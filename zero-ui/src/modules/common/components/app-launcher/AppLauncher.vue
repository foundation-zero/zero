<script setup lang="ts">
import { INCLUDED_APPS, ZeroApps } from "@/apps";
import { Button } from "@/components/ui/button";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { cn } from "@common/lib/utils";
import { RiApps2Line } from "@remixicon/vue";
import type { HTMLAttributes } from "vue";
import { useI18n } from "vue-i18n";
import { ZeroLogo } from "../zero-logo";

// The class goes to the trigger button: the popover itself renders no element.
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const { t } = useI18n();

type App = {
  name: ZeroApps;
  link: string;
};

const APPS: App[] = [
  {
    name: ZeroApps.loads,
    link: "/loads",
  },
  {
    name: ZeroApps.fiberOptics,
    link: "/fiber-optics",
  },
  {
    name: ZeroApps.conning,
    link: "/conning",
  },
  {
    name: ZeroApps.thrs,
    link: "/thrs",
  },
  {
    name: ZeroApps.thrsim,
    link: "/thrsim",
  },
  {
    name: ZeroApps.domestic,
    link: "/domestic",
  },
  {
    name: ZeroApps.powerTags,
    link: "/power-tags",
  },
  {
    name: ZeroApps.alarms,
    link: "/alarms",
  },
  {
    name: ZeroApps.grafana,
    link: "/grafana",
  },
  {
    name: ZeroApps.sailSystem,
    link: "/sail-system",
  },
].filter((app) => INCLUDED_APPS.includes(app.name));
</script>
<template>
  <Popover>
    <PopoverTrigger>
      <Button
        variant="ghost"
        size="icon"
        :class="cn(props.class)"
      >
        <RiApps2Line class="size-5" />
      </Button>
    </PopoverTrigger>
    <PopoverContent class="border-0 p-0">
      <ul class="grid">
        <RouterLink
          v-for="app in APPS"
          :key="app.name"
          :to="app.link"
        >
          <li
            class="flex flex-nowrap items-center px-4 py-3 text-nowrap hover:bg-background hover:text-foreground"
          >
            <ZeroLogo />
            <span class="text-sm font-light uppercase">- {{ t(`apps.${app.name}`) }}</span>
          </li>
        </RouterLink>
      </ul>
    </PopoverContent>
  </Popover>
</template>

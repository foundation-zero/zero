<script setup lang="ts">
import { HoverCard, HoverCardContent, HoverCardTrigger } from "@/components/ui/hover-card";
import { RiInformationLine } from "@remixicon/vue";

/** An info icon that explains a figure on hover or focus. */
defineProps<{ text: string; label: string }>();
</script>

<template>
  <HoverCard :open-delay="100">
    <HoverCardTrigger as-child>
      <button
        type="button"
        class="rounded-sm text-muted-foreground outline-none hover:text-foreground focus-visible:ring-2 focus-visible:ring-brand"
        :aria-label="label"
      >
        <RiInformationLine class="size-4" />
      </button>
    </HoverCardTrigger>
    <HoverCardContent class="w-96 text-sm leading-relaxed">
      <slot>{{ text }}</slot>
    </HoverCardContent>
  </HoverCard>
</template>

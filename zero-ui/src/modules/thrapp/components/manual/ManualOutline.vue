<script setup lang="ts">
import { cn, tScoped } from "@common/lib/utils";
import { ManualSection } from "./manual.types";

const props = defineProps<{ sections: Array<ManualSection>; active?: string; class?: string }>();

const t = tScoped("thrapp.views.documentation");
</script>

<template>
  <nav
    :aria-label="t('outline')"
    :class="
      cn('flex flex-col gap-3.5 rounded-lg border border-border bg-background p-5', props.class)
    "
  >
    <p class="text-xs/3 text-muted-foreground uppercase">
      {{ t("outline") }}
    </p>
    <a
      v-for="section in sections"
      :key="section.id"
      :href="`#${section.id}`"
      :aria-current="section.id === active ? 'location' : undefined"
      :class="
        cn(
          'text-sm/3.5 font-medium text-muted-foreground transition-colors hover:text-foreground',
          section.id === active && 'text-foreground',
        )
      "
    >
      {{ section.title }}
    </a>
  </nav>
</template>

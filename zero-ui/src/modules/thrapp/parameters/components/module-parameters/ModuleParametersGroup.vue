<script setup lang="ts">
import { cn } from "@/modules/common/lib/utils";
import { HTMLAttributes } from "vue";

const props = defineProps<{
  class?: HTMLAttributes["class"];
  /** Names the group above its note, so it shows only while the group is unused. */
  title?: string;
  /** Why the group's parameters are not used now; set, it dims them. They stay editable. */
  unusedNote?: string;
}>();
</script>

<template>
  <section
    data-slot="parameters-group"
    :data-unused="unusedNote ? '' : undefined"
    :class="cn('grid gap-2', props.class)"
  >
    <header
      v-if="title && unusedNote"
      class="pt-2 text-xs font-semibold tracking-wide text-muted-foreground uppercase"
    >
      {{ title }}
    </header>
    <p
      v-if="unusedNote"
      class="text-xs text-muted-foreground"
    >
      {{ unusedNote }}
    </p>
    <ul :class="cn('grid gap-2', { 'opacity-50': unusedNote })">
      <slot />
    </ul>
  </section>
</template>

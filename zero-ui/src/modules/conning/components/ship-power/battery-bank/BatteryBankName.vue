<script setup lang="ts">
import { cn, tScoped } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { injectRegionTitleId } from "../../../lib/conning.utils";

/** A bank's number, as on the single line: 41–46. Screen readers hear "Bank 41". */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const id = injectRegionTitleId();
const t = tScoped("conning.shipPower");
</script>

<template>
  <h4
    :id="id"
    :class="cn('font-ui! text-foreground text-base leading-8 font-semibold', props.class)"
  >
    <span class="sr-only">{{ t("bank") }}&nbsp;</span>
    <slot />
  </h4>
</template>

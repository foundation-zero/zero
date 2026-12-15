<script setup lang="ts">
import { isDefined } from "@/modules/common/lib/utils";
import { computed, toRef } from "vue";
import { FieldRendererProps } from ".";
import { BitNames, setBits } from "../components/heat-pump";
import { getFieldValue } from "../providers";
import { useTranslations } from "../tooltips";

const props = defineProps<FieldRendererProps<number> & { names: BitNames }>();

const value = getFieldValue(toRef(props, "value"));

const { items } = useTranslations();

const text = computed(() => {
  if (!isDefined(value.value)) return undefined;
  const bits = setBits(value.value, props.names);
  if (bits.length === 0) return items("noBitsSet");
  return bits
    .map((bit) => (typeof bit === "number" ? items("bit", { number: bit }) : items(bit)))
    .join(", ");
});
</script>

<template>
  <span v-if="text">{{ text }}</span>
</template>

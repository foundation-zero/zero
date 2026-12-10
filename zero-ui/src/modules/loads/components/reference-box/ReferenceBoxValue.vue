<script setup lang="ts">
import AnimatedNumber from "@/modules/common/components/animated-number/AnimatedNumber.vue";
import { cn } from "@/modules/common/lib/utils";
import { Nullable } from "@/modules/common/types";
import { HTMLAttributes } from "vue";
import { formatLoadFn } from "../../lib/utils";
import { VariableUnit } from "../../types";

const props = defineProps<{
  class?: HTMLAttributes["class"];
  type: VariableUnit;
  value: Nullable<number> | undefined;
}>();
</script>

<template>
  <div
    data-slot="target-box-value"
    :class="
      cn(
        'relative rounded-sm border border-attention px-2 font-headers text-sm font-semibold text-constructive',
        props.class,
      )
    "
  >
    <AnimatedNumber
      :to="props.value"
      :format="formatLoadFn(props.type)"
    />
  </div>
</template>

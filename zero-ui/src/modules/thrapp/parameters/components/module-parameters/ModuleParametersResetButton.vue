<script setup lang="ts">
import { Button } from "@/components/ui/button";
import { tScoped } from "@/modules/common/lib/utils";
import { ControlledModule } from "@/modules/thrapp/lib/consts";
import { createParametersResetContext } from "@/modules/thrapp/mimics/providers/forms.parameters-reset";
import { RiResetLeftLine } from "@remixicon/vue";

const props = defineProps<{ module: ControlledModule }>();

const t = tScoped("thrapp.parameters");

const { isResettable, error, reset } = createParametersResetContext(props.module);
</script>

<template>
  <div class="flex flex-col items-end gap-1">
    <Button
      :disabled="!isResettable"
      @click="reset"
    >
      {{ t("actions.resetToDefaults") }}<RiResetLeftLine />
    </Button>
    <span
      v-if="error"
      class="text-destructive text-xs font-normal"
    >
      {{ error }}
    </span>
  </div>
</template>

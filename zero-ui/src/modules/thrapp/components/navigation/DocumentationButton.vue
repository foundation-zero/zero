<script setup lang="ts">
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { ICON_BUTTON_CLASS } from "@/modules/common/components/navigation";
import { cn, tScoped } from "@/modules/common/lib/utils";
import { RiBookOpenLine } from "@remixicon/vue";
import { useThrappNavigation } from "./navigation.utils";

const t = tScoped("thrapp.components.navigation");

const { documentation } = useThrappNavigation();
</script>

<template>
  <Tooltip>
    <TooltipTrigger as-child>
      <Button
        as-child
        variant="ghost"
        size="icon"
        :class="
          cn(
            ICON_BUTTON_CLASS,
            'relative rounded-xs hover:bg-foreground/5 focus-visible:ring-2 focus-visible:ring-brand',
            documentation.active &&
              'bg-foreground/5 text-foreground after:absolute after:inset-x-0 after:bottom-0 after:mx-auto after:h-0.5 after:w-5 after:rounded-[1px] after:bg-attention',
          )
        "
      >
        <RouterLink
          :to="documentation.to"
          :aria-current="documentation.active ? 'page' : undefined"
          :aria-label="t('documentation')"
          data-testid="documentation-button"
        >
          <RiBookOpenLine class="size-5" />
        </RouterLink>
      </Button>
    </TooltipTrigger>
    <TooltipContent>{{ t("documentation") }}</TooltipContent>
  </Tooltip>
</template>

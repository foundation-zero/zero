<script setup lang="ts">
import {
  DynamicLegend,
  LegendTrigger,
  MIMIC_LEGEND_MAP,
} from "@/modules/thrapp/components/legends";
import {
  MimicViewport,
  MimicZoomProvider,
  ZoomControls,
} from "@/modules/thrapp/components/mimic-viewport";
import { MimicTooltipProvider } from "@/modules/thrapp/components/tooltip";
import NoopTooltipProvider from "@/modules/thrapp/components/tooltip/NoopTooltipProvider.vue";
import GridPattern from "@/modules/thrapp/mimics/modules/GridPattern.vue";
import { GraphQLProvider, MockProvider } from "@/modules/thrapp/mimics/providers";
import { useThrsHistory } from "@/modules/thrapp/stores/history";
import { useDemoMode } from "@common/lib/demo";
import { storeToRefs } from "pinia";
import { computed, watchEffect } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import {
  BiminiViewBox,
  BiminiViewOptions,
  createBiminiViewContext,
  provideBiminiViewContext,
} from "../mimics/components/bimini-view";
import {
  createLayerFilterContext,
  LAYER_FILTER_OPTIONS,
  LayerFilterBox,
  LayerFilterTrigger,
  provideLayerFilterContext,
} from "../mimics/components/layer-filter";
import { MIMICS, MimicKey } from "../router/mimics";

// In demo mode, or with `?demo`, the mimics show mock data instead of the THRS data.
const demoMode = useDemoMode();
const provider = computed(() => (demoMode.value ? MockProvider : GraphQLProvider));

const { currentRoute } = useRouter();

const currentModule = computed(() => currentRoute.value.params.module as MimicKey);
const currentMimic = computed(() => MIMICS[currentModule.value]);
const currentLegend = computed(() => MIMIC_LEGEND_MAP[currentModule.value]);
const layerFilters = computed(() =>
  LAYER_FILTER_OPTIONS.filter((option) => currentMimic.value?.layerFilters?.[option]),
);

provideLayerFilterContext(createLayerFilterContext());
provideBiminiViewContext(createBiminiViewContext());

const { t } = useI18n();

// Only query the data of the open mimic; demo mode uses mock data instead.
const { activeQuery } = storeToRefs(useThrsHistory());
watchEffect(() => (activeQuery.value = demoMode.value ? undefined : currentMimic.value?.query));
</script>
<template>
  <component :is="provider">
    <MimicZoomProvider :key="currentModule">
      <section class="relative -mx-4 -mt-4 flex min-h-0 grow flex-col md:-mx-6 md:-mt-6 md:-mb-6">
        <GridPattern class="absolute top-0 right-0 bottom-0 left-0 h-full w-full" />

        <MimicTooltipProvider v-if="currentMimic">
          <!-- Keyed by module, so switching mimics starts again at fit-to-screen. -->

          <div class="relative z-1 flex min-h-0 min-w-0 flex-1">
            <aside
              v-if="layerFilters.length"
              class="hidden shrink-0 flex-col gap-10 overflow-y-auto py-11 pr-4 pl-10.5 xl:flex"
            >
              <!-- Stacked view cards share one width. -->
              <BiminiViewBox
                v-if="currentMimic.biminiView"
                class="w-auto"
              />
              <LayerFilterBox
                :options="layerFilters"
                class="w-auto"
              >
                <template
                  v-if="currentMimic.biminiView"
                  #title
                >
                  {{ t("thrapp.labels.mimicView") }}
                </template>
              </LayerFilterBox>
            </aside>

            <MimicViewport class="min-w-0 flex-1">
              <component :is="currentMimic.component" />
            </MimicViewport>
          </div>
        </MimicTooltipProvider>

        <footer
          class="absolute bottom-3 left-0 z-10 flex w-full items-center justify-between px-3 md:bottom-4 md:px-4"
        >
          <div class="flex items-center gap-4">
            <LegendTrigger v-if="currentLegend">
              <NoopTooltipProvider>
                <DynamicLegend :legend="currentLegend" />
              </NoopTooltipProvider>
            </LegendTrigger>

            <div
              v-if="layerFilters.length"
              class="xl:hidden"
            >
              <LayerFilterTrigger :options="layerFilters">
                <template v-if="currentMimic?.biminiView">
                  <BiminiViewOptions />
                  <h3
                    class="border-t border-border-subtle pt-4 font-ui! text-sm leading-3.5! font-medium"
                  >
                    {{ t("thrapp.labels.mimicView") }}
                  </h3>
                </template>
              </LayerFilterTrigger>
            </div>
          </div>

          &nbsp;

          <ZoomControls />
        </footer>
      </section>
    </MimicZoomProvider>
  </component>
</template>

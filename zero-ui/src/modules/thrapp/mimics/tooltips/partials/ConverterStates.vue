<script setup lang="ts">
import { computed } from "vue";
import { useTranslations } from "..";
import { DcConverterActiveCount, DcConverterStatusProps } from "../../components/dc-converter";
import { getMimicDataProvider } from "../../providers";
import { FieldRenderer } from "../../renderers";
import * as Partials from "./";

const props = defineProps<{
  converters: DcConverterStatusProps["sources"];
  label: "yardTag" | "technicalName";
}>();

const { items } = useTranslations();

const { getSensorValue } = getMimicDataProvider();
const sensors = props.converters.map((converter) => getSensorValue(converter));
const active = computed(() => sensors.map(({ value: sensor }) => sensor?.active?.value));
</script>

<template>
  <Partials.ListItem no-source>
    {{ items("state") }}
    <template #value>
      <DcConverterActiveCount :active="active" />
    </template>
  </Partials.ListItem>
  <Partials.ConverterRows
    :converters="converters"
    :label="label"
  >
    <template #value="{ index }">
      <FieldRenderer.HeatPumpMode :value="active[index]" />
    </template>
  </Partials.ConverterRows>
</template>

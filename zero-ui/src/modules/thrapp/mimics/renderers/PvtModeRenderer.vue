<script setup lang="ts">
import { ThrsControlPvtGroupControlModeName } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { toRef } from "vue";
import { FieldRendererProps } from ".";
import { PvtMode } from "../components/pvt";
import { getFieldValue } from "../providers";

const props = defineProps<FieldRendererProps<ThrsControlPvtGroupControlModeName>>();

const value = getFieldValue(toRef(props, "value"));
</script>

<template>
  <PvtMode :mode="value ?? ThrsControlPvtGroupControlModeName.Idle" />
</template>

<script setup lang="ts">
import { useI18n } from "vue-i18n";

/** Stands in for a value whose data source does not exist yet. */
const { t } = useI18n();
</script>

<template>
  <span :aria-label="t('labels.placeholder')">⚠️</span>
</template>

<script setup lang="ts">
import { AppHeaderLogo } from "@/modules/common/components/navigation";
import { useI18n } from "vue-i18n";

const { t } = useI18n();
</script>

<template>
  <AppHeaderLogo :to="{ name: 'thrs' }">{{ t("apps.thrs") }}</AppHeaderLogo>
</template>

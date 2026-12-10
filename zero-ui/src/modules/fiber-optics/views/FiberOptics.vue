<script setup lang="ts">
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useI18n } from "vue-i18n";
import { FIBER_OPTICS_COLUMNS, type FiberOpticRow, UNIT_LABELS } from "../lib/consts";
import { fieldValue, formatValue, useFiberOpticsValues } from "../lib/live";

const { t } = useI18n();

const values = useFiberOpticsValues();

const cellValue = (row: FiberOpticRow, colIndex: number): string => {
  const field = row.fields[colIndex];
  return field === null ? "-" : formatValue(fieldValue(values.value, field));
};
</script>

<template>
  <article class="grid grid-cols-1 gap-6 pb-4 lg:grid-cols-2 lg:gap-12">
    <div
      v-for="mast in FIBER_OPTICS_COLUMNS"
      :key="mast.titleKey"
      class="flex flex-col gap-4"
    >
      <h2 class="text-lg font-semibold">
        {{ t(mast.titleKey) }}
      </h2>

      <div class="grid grid-cols-1 gap-3">
        <Card
          v-for="card in mast.cards"
          :key="card.titleKey"
          class="py-4"
        >
          <CardHeader class="px-4 pb-2">
            <CardTitle class="text-sm">
              {{ t(card.titleKey) }}
            </CardTitle>
          </CardHeader>

          <CardContent class="px-2 pt-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead class="w-24">
                    {{ t("fiberOptics.table.location") }}
                  </TableHead>
                  <TableHead
                    v-for="col in card.columns"
                    :key="col.titleKey"
                    class="text-right"
                  >
                    {{ t(col.titleKey) }} ({{ UNIT_LABELS[col.unit] }})
                  </TableHead>
                </TableRow>
              </TableHeader>

              <TableBody>
                <TableRow
                  v-for="row in card.rows"
                  :key="row.label"
                >
                  <TableCell class="font-medium">
                    {{ row.label }}
                  </TableCell>
                  <TableCell
                    v-for="(col, colIndex) in card.columns"
                    :key="col.titleKey"
                    class="text-right font-mono"
                  >
                    {{ cellValue(row, colIndex) }}
                  </TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </div>
    </div>
  </article>
</template>

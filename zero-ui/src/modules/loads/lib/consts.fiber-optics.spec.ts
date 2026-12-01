import { describe, expect, test } from "vitest";
import { FIBER_OPTICS_COLUMNS } from "./consts.fiber-optics";
import { VARIABLE_IDS } from "./consts.variables";

const fiberVariableIds = FIBER_OPTICS_COLUMNS.flatMap((column) =>
  column.cards.flatMap((card) => card.rows.flatMap((row) => row.variableIds)),
);

describe("FIBER_OPTICS_COLUMNS", () => {
  test.each(fiberVariableIds)("variable '%s' is a known variable id", (variableId) => {
    expect(VARIABLE_IDS).toContain(variableId);
  });

  test("shows the forestay only on the mizzen mast", () => {
    const forestayCardsByMast = FIBER_OPTICS_COLUMNS.map((column) => [
      column.titleKey,
      column.cards.filter((card) => card.titleKey === "loads.fiberOptics.cards.forestay").length,
    ]);

    expect(forestayCardsByMast).toEqual([
      ["loads.fiberOptics.columns.mizzenMast", 1],
      ["loads.fiberOptics.columns.mainMast", 0],
    ]);
  });
});

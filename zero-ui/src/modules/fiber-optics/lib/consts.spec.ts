import { describe, expect, test } from "vitest";
import { FIBER_OPTICS_COLUMNS, graphqlName } from "./consts";

describe("FIBER_OPTICS_COLUMNS", () => {
  test.each(
    FIBER_OPTICS_COLUMNS.flatMap((mast) =>
      mast.cards.flatMap((card) => card.rows.map((row) => ({ mast: mast.titleKey, card, row }))),
    ),
  )("$mast $card.titleKey $row.label has a field or null per column", ({ card, row }) => {
    expect(row.fields).toHaveLength(card.columns.length);
  });

  test("shows each field once", () => {
    const fields = FIBER_OPTICS_COLUMNS.flatMap((mast) =>
      mast.cards.flatMap((card) => card.rows.flatMap((row) => row.fields)),
    ).filter((field) => field !== null);

    expect(new Set(fields).size).toBe(fields.length);
  });

  test("shows the forestay only on the mizzen mast", () => {
    const forestayCardsByMast = FIBER_OPTICS_COLUMNS.map((mast) => [
      mast.titleKey,
      mast.cards.filter((card) => card.titleKey === "fiberOptics.cards.forestay").length,
    ]);

    expect(forestayCardsByMast).toEqual([
      ["fiberOptics.columns.mizzenMast", 1],
      ["fiberOptics.columns.mainMast", 0],
    ]);
  });
});

describe("graphqlName", () => {
  test.each([
    ["mm-mast-fa-deflection100", "mmMastFaDeflection100"],
    ["mz-mast-strain-s9-aft-port", "mzMastStrainS9AftPort"],
    ["mm-mast-fa-deflection-spr1", "mmMastFaDeflectionSpr1"],
  ])("names %s %s", (field, name) => {
    expect(graphqlName(field)).toBe(name);
  });
});

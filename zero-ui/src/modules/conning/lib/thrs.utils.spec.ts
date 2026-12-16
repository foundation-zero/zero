import { describe, expect, it } from "vitest";
import type { QueryConningData } from "../graphql/queries.types";
import { pvtGroupMode } from "./thrs.utils";

const pvt = (automationMode: string | null, aft: string | null) =>
  ({
    thrs: {
      controller: {
        pvt: {
          automationMode: automationMode === null ? null : { mode: automationMode },
          controlMode: { fwd: { mode: "idle" }, aft: aft === null ? null : { mode: aft } },
        },
      },
    },
  }) as unknown as QueryConningData;

describe("pvtGroupMode", () => {
  it("knows a group's mode while the PVT runs automatically", () => {
    expect(pvtGroupMode("aft")(pvt("AUTOMATIC", "recovery"))).toBe("recovery");
    expect(pvtGroupMode("fwd")(pvt("AUTOMATIC", "recovery"))).toBe("idle");
  });

  it("knows no mode in manual, before the data is read, or without a group's mode", () => {
    expect(pvtGroupMode("aft")(pvt("MANUAL", "recovery"))).toBeUndefined();
    expect(pvtGroupMode("aft")(pvt(null, "recovery"))).toBeUndefined();
    expect(pvtGroupMode("aft")(undefined)).toBeUndefined();
    expect(pvtGroupMode("aft")(pvt("AUTOMATIC", null))).toBeUndefined();
    expect(pvtGroupMode("owners")(pvt("AUTOMATIC", "recovery"))).toBeUndefined();
  });
});

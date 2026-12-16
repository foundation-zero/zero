import { describe, expect, it } from "vitest";
import type { QueryConningData } from "../graphql/queries.types";
import { heatStorageEnergy, heatStorageStateOfCharge, pvtGroupMode } from "./thrs.utils";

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

const KILOWATT_HOUR = 3.6e6; // J

/** THRS control's PCM charge controllers, with each module's charge (a ratio) and energy (kWh). */
const pcm = (...modules: ({ charge: number | null; energy: number | null } | null)[]) =>
  ({
    thrs: {
      controller: {
        pcm: Object.fromEntries(
          modules.map((module, index) => [
            `pcmModule${index + 1}ChargeController`,
            module && {
              charge: { value: module.charge },
              energy: { value: module.energy === null ? null : module.energy * KILOWATT_HOUR },
            },
          ]),
        ),
      },
    },
  }) as unknown as QueryConningData;

const module = (charge: number, energy: number) => ({ charge, energy });

describe("heat storage", () => {
  it("knows the state of charge as the modules' mean, and the energy as their sum", () => {
    const data = pcm(module(0.5, 3.5), module(1, 7), module(0, 0), module(0.25, 1.75));

    expect(heatStorageStateOfCharge(data)).toBeCloseTo(0.4375);
    expect(heatStorageEnergy(data)).toBeCloseTo(12.25 * KILOWATT_HOUR);
  });

  it("knows neither while any module's is unknown, as before THRS control anchors it", () => {
    const unanchored = pcm(module(0.5, 3.5), module(1, 7), module(0, 0), {
      charge: null,
      energy: null,
    });
    const missing = pcm(module(0.5, 3.5), module(1, 7), module(0, 0), null);

    for (const data of [unanchored, missing, undefined]) {
      expect(heatStorageStateOfCharge(data)).toBeUndefined();
      expect(heatStorageEnergy(data)).toBeUndefined();
    }
  });
});

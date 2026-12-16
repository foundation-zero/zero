import { describe, expect, it } from "vitest";
import type { QueryConningData } from "../graphql/queries.types";
import {
  heatRecoveryPower,
  heatStorageEnergy,
  heatStorageStateOfCharge,
  pvtGroupMode,
} from "./thrs.utils";

const pvt = (automationMode: string | null, aft: string | null) =>
  ({
    thrs: {
      controller: {
        pvt: {
          automationMode: automationMode === null ? null : { mode: automationMode },
          controlMode: { fwd: { mode: "IDLE" }, aft: aft === null ? null : { mode: aft } },
        },
      },
    },
  }) as unknown as QueryConningData;

describe("pvtGroupMode", () => {
  it("knows a group's mode while the PVT runs automatically", () => {
    expect(pvtGroupMode("aft")(pvt("AUTOMATIC", "RECOVERY"))).toBe("RECOVERY");
    expect(pvtGroupMode("fwd")(pvt("AUTOMATIC", "RECOVERY"))).toBe("IDLE");
  });

  it("knows no mode in manual, before the data is read, or without a group's mode", () => {
    expect(pvtGroupMode("aft")(pvt("MANUAL", "RECOVERY"))).toBeUndefined();
    expect(pvtGroupMode("aft")(pvt(null, "RECOVERY"))).toBeUndefined();
    expect(pvtGroupMode("aft")(undefined)).toBeUndefined();
    expect(pvtGroupMode("aft")(pvt("AUTOMATIC", null))).toBeUndefined();
    expect(pvtGroupMode("owners")(pvt("AUTOMATIC", "RECOVERY"))).toBeUndefined();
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

type HeatRecovery = {
  /** Into the boiler water from the adsorption chiller, the HVAC, the DC and drives circuits and the heat pump, in W. */
  boilerWater: [number | null, number | null, number | null, number | null, number | null];
  /** As THRS control measures them on the PCM's side, in W: negative while the PCM takes heat in. */
  thrustersPcm: number | null;
  pvtPcm: number | null;
  heaterOn: boolean | null;
};

const heat = (value: number | null) => ({ heat: { value } });

const recovery = ({ boilerWater, thrustersPcm, pvtPcm, heaterOn }: HeatRecovery) =>
  ({
    thrs: {
      controller: {
        dhw: {
          dhwAdsorptionExchanger: heat(boilerWater[0]),
          dhwHvacExchanger: heat(boilerWater[1]),
          dhwDcExchanger: heat(boilerWater[2]),
          dhwDrivesExchanger: heat(boilerWater[3]),
          dhwHeatpumpHeat: heat(boilerWater[4]),
        },
        pcm: {
          controlValues: { pcmModule1: heaterOn === null ? null : { on: { value: heaterOn } } },
        },
        pvt: { pvtPcmHeat: heat(pvtPcm) },
        thrusters: { thrustersPcmHeat: heat(thrustersPcm) },
      },
    },
  }) as unknown as QueryConningData;

const idle: HeatRecovery = {
  boilerWater: [0, 0, 0, 0, 0],
  thrustersPcm: 0,
  pvtPcm: 0,
  heaterOn: false,
};

describe("heatRecoveryPower", () => {
  it("adds the heat into the boiler water and into the PCM", () => {
    const data = recovery({
      boilerWater: [1000, 500, 2000, 3000, 4000],
      thrustersPcm: -6000,
      pvtPcm: -8000,
      heaterOn: false,
    });

    expect(heatRecoveryPower(data)).toBe(24500);
  });

  it("counts PCM module 1's heater at 2.8 kW while it is on", () => {
    expect(heatRecoveryPower(recovery({ ...idle, heaterOn: true }))).toBe(2800);
    expect(heatRecoveryPower(recovery(idle))).toBe(0);
  });

  it("goes below zero when the loop loses more heat than it takes in", () => {
    const data = recovery({ ...idle, boilerWater: [0, 0, 500, 0, 0], pvtPcm: 1500 });

    expect(heatRecoveryPower(data)).toBe(-1000);
  });

  it("adds the parts it knows, counting an unknown part as nothing", () => {
    const data = recovery({
      boilerWater: [1000, null, 2000, 3000, null],
      thrustersPcm: null,
      pvtPcm: -8000,
      heaterOn: null,
    });

    expect(heatRecoveryPower(data)).toBe(14000);
  });

  it("knows no power while no heat is known, the heater being off, or before the data is read", () => {
    const noHeat: HeatRecovery = {
      boilerWater: [null, null, null, null, null],
      thrustersPcm: null,
      pvtPcm: null,
      heaterOn: false,
    };

    expect(heatRecoveryPower(recovery(noHeat))).toBeUndefined();
    expect(heatRecoveryPower(recovery({ ...noHeat, heaterOn: true }))).toBe(2800);
    expect(heatRecoveryPower(undefined)).toBeUndefined();
  });
});

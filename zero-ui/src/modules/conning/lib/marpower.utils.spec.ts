import { describe, expect, it } from "vitest";
import { BATTERY_BANK_PACKS } from "../graphql/queries";
import type { QueryConningData } from "../graphql/queries.types";
import {
  bankChargingState,
  bankStateOfCharge,
  batteriesEnergy,
  batteriesStateOfCharge,
  couplingClosed,
  driveEnabled,
  drivePower,
  propulsionPower,
  solarPower,
  solarPowerTotal,
} from "./marpower.utils";

const value = <T>(value: T | null) => (value === null ? null : { value });

const pack = ({
  soc = null as number | null,
  charging = false as boolean | null,
  discharging = false as boolean | null,
  energy = [null, null, null] as (number | null)[],
}) => ({
  stateOfCharge: value(soc),
  charging: value(charging),
  disCharging: value(discharging),
  energy1: value(energy[0]),
  energy2: value(energy[1]),
  energy3: value(energy[2]),
});

const marpower = (marpower: Record<string, unknown>) =>
  ({ marpower }) as unknown as QueryConningData;

const batteries = (packs: Record<string, ReturnType<typeof pack> | null>) =>
  marpower({ _45Battery: { pack: packs } });

describe("battery banks", () => {
  it("knows a bank's state of charge as the mean of its packs', as a ratio", () => {
    const data = batteries({
      _05_42_1: pack({ soc: 40 }),
      _05_42_2: pack({ soc: 60 }),
      _05_42_3: pack({ soc: 80 }),
      _05_43_1: pack({ soc: 10 }),
      _05_43_2: null,
    });

    expect(bankStateOfCharge(42)(data)).toBeCloseTo(0.6);
    expect(bankStateOfCharge(43)(data)).toBeUndefined();
    expect(batteriesStateOfCharge(data)).toBeUndefined();
  });

  const bank42 = (...packs: ReturnType<typeof pack>[]) =>
    batteries(Object.fromEntries(packs.map((p, index) => [`_05_42_${index + 1}`, p])));

  it("charges while a pack charges, discharges while one discharges, else is idle", () => {
    expect(bankChargingState(42)(bank42(pack({}), pack({ charging: true }), pack({})))).toBe(
      "charging",
    );
    expect(bankChargingState(42)(bank42(pack({}), pack({}), pack({ discharging: true })))).toBe(
      "discharging",
    );
    expect(bankChargingState(42)(bank42(pack({}), pack({}), pack({})))).toBe("idle");
  });

  it("knows no charging state while a pack's is unknown", () => {
    expect(bankChargingState(42)(bank42(pack({}), pack({}), pack({ charging: null })))).toBe(
      undefined,
    );
    expect(bankChargingState(42)(bank42(pack({}), pack({})))).toBeUndefined();
    expect(bankChargingState(42)(undefined)).toBeUndefined();
  });

  it("adds up the strings' energy in J, while every string's is known", () => {
    const allPacks = (last: ReturnType<typeof pack>) => {
      const packs = Object.entries(BATTERY_BANK_PACKS).flatMap(([bank, count]) =>
        Array.from({ length: count }, (_, index) => `_05_${bank}_${index + 1}`),
      );
      return batteries(
        Object.fromEntries(
          packs.map((name, index) => [
            name,
            index === packs.length - 1 ? last : pack({ energy: [10, 20, 30] }),
          ]),
        ),
      );
    };

    expect(batteriesEnergy(allPacks(pack({ energy: [10, 20, 30] })))).toBe(22 * 60 * 3.6e6);
    expect(batteriesEnergy(allPacks(pack({ energy: [10, 20, null] })))).toBeUndefined();
  });
});

describe("couplings", () => {
  it("reads whether a coupling's switch is closed", () => {
    const data = marpower({
      _45Dc700V: {
        dcSwitch: { _05_71Q101: { closed: value(false) }, _05_76Q101: { closed: null } },
      },
    });

    expect(couplingClosed(71)(data)).toBe(false);
    expect(couplingClosed(76)(data)).toBeUndefined();
  });
});

describe("solar", () => {
  const solar = (owners: number | null) =>
    marpower({
      _45Solar: {
        dcDcConverter: {
          _04_31T101: { hvdcPower: value(owners) },
          _04_32T101: { hvdcPower: value(2000) },
          _04_32T102: { hvdcPower: value(3000) },
        },
      },
    });

  it("reads each array's power in W, and their total while all are known", () => {
    expect(solarPower("_04_32T101")(solar(1000))).toBe(2000);
    expect(solarPowerTotal(solar(1000))).toBe(6000);
    expect(solarPowerTotal(solar(null))).toBeUndefined();
  });
});

describe("thruster drives", () => {
  const drives = (fwd2: number | null) =>
    marpower({
      _150000Propulsion: {
        pcsFwdAra1: { power: value(20), vpEnable: value(true) },
        pcsFwdAra2: { power: value(fwd2), vpEnable: value(false) },
        pcsAftAra1: { power: value(-5), vpEnable: value(true) },
        pcsAftAra2: { power: value(-5), vpEnable: value(true) },
      },
    });

  it("adds up the drives' power in W, while all are known", () => {
    expect(drivePower("pcsFwdAra1", "pcsFwdAra2")(drives(30))).toBe(50e3);
    expect(drivePower("pcsFwdAra1", "pcsFwdAra2")(drives(null))).toBeUndefined();
  });

  it("counts the propulsion's power as generation while it regenerates", () => {
    expect(propulsionPower(drives(30))).toBe(-40e3);
  });

  it("reads whether a drive is enabled", () => {
    expect(driveEnabled("pcsFwdAra2")(drives(30))).toBe(false);
    expect(driveEnabled("pcsAftAra1")(undefined)).toBeUndefined();
  });
});

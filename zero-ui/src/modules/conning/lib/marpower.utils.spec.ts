import { describe, expect, it } from "vitest";
import {
  BATTERY_BANK_PACKS,
  DC_24V_POWER_SUPPLIES,
  RING_SWITCHES,
  SHORE_CONVERTERS,
  THRUSTER_DRIVES,
} from "../graphql/queries";
import type { QueryConningData } from "../graphql/queries.types";
import {
  ac400VCurrent,
  bankChargingState,
  bankStateOfCharge,
  batteriesEnergy,
  batteriesStateOfCharge,
  couplingClosed,
  dc24VCurrent,
  dc350VCurrent,
  dc700VCurrent,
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

describe("circuit loads", () => {
  it("knows the 400 V AC load as the phases' mean, the two incomers added per phase", () => {
    const incomers = (l3: number | null) =>
      marpower({
        _45Ac400V: {
          breaker: {
            _10P0_1_100Q01: { l1Current: value(15), l2Current: value(11), l3Current: value(l3) },
            _10P0_3_300Q01: { l1Current: value(15), l2Current: value(16), l3Current: value(11) },
          },
        },
      });

    expect(ac400VCurrent(incomers(13))).toBeCloseTo(27);
    expect(ac400VCurrent(incomers(null))).toBeUndefined();
  });

  it("knows the 350 V DC load as what the converters feed into the bus", () => {
    const converters = (last: number | null) =>
      marpower({
        _45Dc350V: {
          dcDcConverter: {
            _02_71T101: { lvdcCurrent: value(1.6) },
            _02_71T102: { lvdcCurrent: value(-3.1) },
            _02_72T101: { lvdcCurrent: value(2.3) },
            _02_72T102: { lvdcCurrent: value(last) },
          },
        },
      });

    expect(dc350VCurrent(converters(11.1))).toBeCloseTo(11.9);
    expect(dc350VCurrent(converters(null))).toBeUndefined();
  });

  it("knows the 24 V DC load as what the power supplies and the emergency battery deliver", () => {
    const supplies = (count: number, battery: number | null = -0.5, current = 9) =>
      marpower({
        _45Dc24V: {
          battery: { _14E2: { current: value(battery) } },
          powerSupply: Object.fromEntries(
            DC_24V_POWER_SUPPLIES.slice(0, count).map((supply) => [
              supply,
              { current: value(current) },
            ]),
          ),
        },
      });

    expect(dc24VCurrent(supplies(11))).toBe(98.5);
    expect(dc24VCurrent(supplies(11, 40, 0))).toBe(40);
    expect(dc24VCurrent(supplies(11, null))).toBeUndefined();
    expect(dc24VCurrent(supplies(10))).toBeUndefined();
  });
});

describe("700 V DC load", () => {
  const packNames = Object.entries(BATTERY_BANK_PACKS).flatMap(([bank, count]) =>
    Array.from({ length: count }, (_, index) => `_05_${bank}_${index + 1}`),
  );

  /** The ring's sources: shore modules [running, A], each pack's kW, solar W, each drive's kW. */
  const ring = ({
    shore = [false, false, false, false].map((running) => [running, 0]) as [
      boolean | null,
      number | null,
    ][],
    packs = (_index: number) => 0 as number | null,
    solar = 0,
    drives = [0, 0, 0, 0],
    voltages = [700, 0],
  }) =>
    marpower({
      _45Dc700V: {
        dcSwitch: Object.fromEntries(
          RING_SWITCHES.map((coupling, index) => [
            `_05_${coupling}Q101`,
            {
              dcvS0: value(voltages[2 * index] ?? null),
              dcvS1: value(voltages[2 * index + 1] ?? null),
            },
          ]),
        ),
        shoreConverter: Object.fromEntries(
          SHORE_CONVERTERS.map((module, index) => [
            module,
            {
              running: value(shore[index][0]),
              esiBatteryCurrent: value(shore[index][1]),
              esiBatteryVoltage: value(700),
            },
          ]),
        ),
      },
      _45Battery: {
        pack: Object.fromEntries(
          packNames.map((name, index) => [name, { batteryPower: value(packs(index)) }]),
        ),
      },
      _45Solar: {
        dcDcConverter: {
          _04_31T101: { hvdcPower: value(solar) },
          _04_32T101: { hvdcPower: value(0) },
          _04_32T102: { hvdcPower: value(0) },
        },
      },
      _150000Propulsion: Object.fromEntries(
        THRUSTER_DRIVES.map((drive, index) => [drive, { power: value(drives[index]) }]),
      ),
    });

  it("counts the running shore modules, less what the batteries take while they charge", () => {
    const data = ring({
      shore: [
        [true, 10],
        [true, 10],
        [false, 2],
        [false, 2],
      ],
      packs: (index) => (index === 0 ? -4 : 0),
    });

    expect(dc700VCurrent(data)).toBeCloseTo(10e3 / 700);
  });

  it("counts the batteries, the solar arrays and the regenerating drives", () => {
    const data = ring({ packs: () => 1, solar: -7e3, drives: [-10, -10, 5, 0] });

    expect(dc700VCurrent(data)).toBeCloseTo(49e3 / 700);
  });

  it("takes the ring's voltage as the median of its live sections", () => {
    const data = ring({ packs: () => 1, voltages: [690, 0, 700, 1400, 6, 710] });

    expect(dc700VCurrent(data)).toBeCloseTo(22e3 / 705);
  });

  it("knows no load while a source or the ring's voltage is unknown", () => {
    expect(dc700VCurrent(ring({ packs: (index) => (index === 0 ? null : 0) }))).toBeUndefined();
    expect(dc700VCurrent(ring({ voltages: [0, 0] }))).toBeUndefined();
    const unknownShoreCurrent: [boolean, number | null][] = [
      [true, null],
      [false, 0],
      [false, 0],
      [false, 0],
    ];
    expect(dc700VCurrent(ring({ shore: unknownShoreCurrent }))).toBeUndefined();
    const unknownShoreRunning: [boolean | null, number | null][] = [
      [null, 0],
      [false, 0],
      [false, 0],
      [false, 0],
    ];
    expect(dc700VCurrent(ring({ shore: unknownShoreRunning }))).toBeUndefined();
    expect(dc700VCurrent(undefined)).toBeUndefined();
  });
});

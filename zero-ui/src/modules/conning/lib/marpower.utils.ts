import type { BatteryChargingState } from "../components/energy";
import {
  AC_400V_INCOMERS,
  AC_400V_PHASES,
  BATTERY_BANK_PACKS,
  batteryPackName,
  DC_24V_POWER_SUPPLIES,
  DC_350V_CONVERTERS,
  RING_SWITCHES,
  ringSwitchName,
  SHORE_CONVERTERS,
  SOLAR_CONVERTERS,
  THRUSTER_DRIVES,
  type RingSwitch,
} from "../graphql/queries";
import type {
  BatteryPack,
  ConningData,
  SolarConverter,
  ThrusterDrive,
} from "../graphql/queries.types";
import type { LiveValue } from "./live.utils";

/** MarPower sends power in kW and energy in kWh, where the renderers take W and J. */
const KILOWATT = 1e3; // W
const KILOWATT_HOUR = 3.6e6; // J

export type BatteryBank = keyof typeof BATTERY_BANK_PACKS;

const BATTERY_BANKS = Object.keys(BATTERY_BANK_PACKS).map(Number) as BatteryBank[];

const sum = (values: number[]) => values.reduce((total, value) => total + value, 0);

const isNumber = (value: unknown): value is number => typeof value === "number";

/** The values, or undefined while any is unknown, as a total over fewer would look right but be too low. */
const allKnown = (values: unknown[]) => (values.every(isNumber) ? values : undefined);

/**
 * The packs of the banks given; undefined while any of them hasn't sent its values, as a total
 * over fewer packs would look right but be too low.
 */
const packsOf = (data: ConningData | undefined, banks: BatteryBank[]) => {
  const packs = banks.flatMap((bank) =>
    Array.from(
      { length: BATTERY_BANK_PACKS[bank] },
      (_, index) => data?.marpower?._45Battery?.pack?.[batteryPackName(bank, index + 1)],
    ),
  );
  return packs.every((pack) => !!pack) ? packs : undefined;
};

/** Each pack's value, or undefined while any pack's is unknown. */
const everyPack = <T>(
  packs: NonNullable<BatteryPack>[] | undefined,
  valueOf: (pack: NonNullable<BatteryPack>) => T | null | undefined,
) => {
  const values = packs?.map(valueOf);
  return values?.every((value) => value !== null && value !== undefined)
    ? (values as T[])
    : undefined;
};

/** The packs' mean state of charge, as a ratio. Every pack holds three strings alike. */
const stateOfCharge = (packs: NonNullable<BatteryPack>[] | undefined) => {
  const values = everyPack(packs, (pack) => pack.stateOfCharge?.value);
  return values && sum(values) / values.length / 100;
};

/** Charging while a pack charges, discharging while one discharges, idle while none does. */
const chargingState = (
  packs: NonNullable<BatteryPack>[] | undefined,
): BatteryChargingState | undefined => {
  const charging = everyPack(packs, (pack) => pack.charging?.value);
  const discharging = everyPack(packs, (pack) => pack.disCharging?.value);
  if (!charging || !discharging) return undefined;
  if (charging.some(Boolean)) return "charging";
  if (discharging.some(Boolean)) return "discharging";
  return "idle";
};

export const bankStateOfCharge =
  (bank: BatteryBank): LiveValue =>
  (data) =>
    stateOfCharge(packsOf(data, [bank]));

export const bankChargingState =
  (bank: BatteryBank): LiveValue =>
  (data) =>
    chargingState(packsOf(data, [bank]));

export const batteriesStateOfCharge: LiveValue = (data) =>
  stateOfCharge(packsOf(data, BATTERY_BANKS));

export const batteriesChargingState: LiveValue = (data) =>
  chargingState(packsOf(data, BATTERY_BANKS));

/** The energy in all strings, in J. */
export const batteriesEnergy: LiveValue = (data) => {
  const values = everyPack(packsOf(data, BATTERY_BANKS), (pack) => {
    const strings = [pack.energy1?.value, pack.energy2?.value, pack.energy3?.value];
    return strings.every((energy) => typeof energy === "number") ? sum(strings) : undefined;
  });
  return values && sum(values) * KILOWATT_HOUR;
};

export const couplingClosed =
  (coupling: RingSwitch): LiveValue =>
  (data) =>
    data?.marpower?._45Dc700V?.dcSwitch?.[ringSwitchName(coupling)]?.closed?.value;

/** A solar array's power, in W, as its converter sends it. */
export const solarPower =
  (converter: SolarConverter): LiveValue =>
  (data) =>
    data?.marpower?._45Solar?.dcDcConverter?.[converter]?.hvdcPower?.value;

/** The solar arrays' power together, in W; unknown while any array's is. */
export const solarPowerTotal: LiveValue = (data) => {
  const values = SOLAR_CONVERTERS.map((converter) => solarPower(converter)(data));
  return values.every((value) => typeof value === "number") ? sum(values) : undefined;
};

export const driveEnabled =
  (drive: ThrusterDrive): LiveValue =>
  (data) =>
    data?.marpower?._150000Propulsion?.[drive]?.vpEnable?.value;

/** The drives' power together, in W; unknown while any drive's is. Positive while they drive. */
export const drivePower =
  (...drives: ThrusterDrive[]): LiveValue =>
  (data) => {
    const values = drives.map((drive) => data?.marpower?._150000Propulsion?.[drive]?.power?.value);
    return values.every((value) => typeof value === "number") ? sum(values) * KILOWATT : undefined;
  };

/**
 * The propulsion's power as the Energy card counts it, in W: regenerating is generation, so it is
 * positive while the drives regenerate and negative while they drive.
 */
export const propulsionPower: LiveValue = (data) => {
  const power = drivePower(...THRUSTER_DRIVES)(data);
  return typeof power === "number" ? -power : undefined;
};

/** The 400 V AC load, in A: the two grid converters' incomers added per phase, then the phases' mean. */
export const ac400VCurrent: LiveValue = (data) => {
  const breakers = data?.marpower?._45Ac400V?.breaker;
  const currents = allKnown(
    AC_400V_INCOMERS.flatMap((incomer) =>
      AC_400V_PHASES.map((phase) => breakers?.[incomer]?.[phase]?.value),
    ),
  );
  return currents && sum(currents) / AC_400V_PHASES.length;
};

/** The 350 V DC load, in A: what the four DC/DC converters feed into the 350 V bus. */
export const dc350VCurrent: LiveValue = (data) => {
  const converters = data?.marpower?._45Dc350V?.dcDcConverter;
  const currents = allKnown(
    DC_350V_CONVERTERS.map((converter) => converters?.[converter]?.lvdcCurrent?.value),
  );
  return currents && sum(currents);
};

/**
 * The 24 V DC load, in A: what the power supplies of the service and emergency boards deliver, and
 * what the emergency board's battery `=14E2` delivers (negative while it charges), so the load
 * stays right while the emergency board runs on its battery.
 */
export const dc24VCurrent: LiveValue = (data) => {
  const dc24V = data?.marpower?._45Dc24V;
  const currents = allKnown([
    ...DC_24V_POWER_SUPPLIES.map((supply) => dc24V?.powerSupply?.[supply]?.current?.value),
    dc24V?.battery?._14E2?.current?.value,
  ]);
  return currents && sum(currents);
};

/** Below this a ring section is switched off rather than live. */
const LIVE_SECTION_VOLTAGE = 100; // V

const median = (values: number[]) => {
  const sorted = values.toSorted((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
};

/**
 * The ring's voltage, in V: the median of what its switches measure on the live sections, so a
 * section that is switched off, or one reading that is off, doesn't count. Unknown while no section
 * is live.
 */
const ringVoltage = (data: ConningData | undefined) => {
  const switches = data?.marpower?._45Dc700V?.dcSwitch;
  const voltages = RING_SWITCHES.flatMap((coupling) => {
    const ringSwitch = switches?.[ringSwitchName(coupling)];
    return [ringSwitch?.dcvS0?.value, ringSwitch?.dcvS1?.value];
  }).filter((voltage): voltage is number => isNumber(voltage) && voltage >= LIVE_SECTION_VOLTAGE);
  return voltages.length ? median(voltages) : undefined;
};

/**
 * What the shore power converters deliver to the ring, in W. A module counts only while it runs:
 * its current drifts away from 0 while it is idle.
 */
const shorePower = (data: ConningData | undefined) => {
  const modules = data?.marpower?._45Dc700V?.shoreConverter;
  const powers = allKnown(
    SHORE_CONVERTERS.map((name) => {
      const module = modules?.[name];
      const running = module?.running?.value;
      if (running === false) return 0;
      const current = module?.esiBatteryCurrent?.value;
      const voltage = module?.esiBatteryVoltage?.value;
      return running && isNumber(current) && isNumber(voltage) ? current * voltage : undefined;
    }),
  );
  return powers && sum(powers);
};

/** What the batteries deliver to the ring, in W: negative while they charge. */
const batteriesPower = (data: ConningData | undefined) => {
  const powers = everyPack(packsOf(data, BATTERY_BANKS), (pack) => pack.batteryPower?.value);
  return powers && sum(powers) * KILOWATT;
};

/** What the solar arrays deliver to the ring, in W: MarPower sends it negative. */
const solarDelivered = (data: ConningData | undefined) => {
  const power = solarPowerTotal(data);
  return isNumber(power) ? -power : undefined;
};

/** What the drives deliver to the ring while they regenerate, in W. */
const regeneratedPower = (data: ConningData | undefined) => {
  const powers = allKnown(
    THRUSTER_DRIVES.map((drive) => data?.marpower?._150000Propulsion?.[drive]?.power?.value),
  );
  return powers && sum(powers.map((power) => Math.max(0, -power))) * KILOWATT;
};

/**
 * The 700 V DC load, in A: everything the ring delivers, which is what flows into it, as it stores
 * nothing. That is what the shore converters, the batteries, the solar arrays and the regenerating
 * drives deliver, over the ring's voltage. It includes what goes on to the 400, 350 and 24 V circuits.
 */
export const dc700VCurrent: LiveValue = (data) => {
  const voltage = ringVoltage(data);
  const powers = allKnown([
    shorePower(data),
    batteriesPower(data),
    solarDelivered(data),
    regeneratedPower(data),
  ]);
  return voltage && powers && sum(powers) / voltage;
};

import type { BatteryChargingState } from "../components/energy";
import {
  BATTERY_BANK_PACKS,
  batteryPackName,
  ringSwitchName,
  SOLAR_CONVERTERS,
  THRUSTER_DRIVES,
  type RingSwitch,
} from "../graphql/queries";
import type {
  BatteryPack,
  QueryConningData,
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

/**
 * The packs of the banks given; undefined while any of them hasn't sent its values, as a total
 * over fewer packs would look right but be too low.
 */
const packsOf = (data: QueryConningData | undefined, banks: BatteryBank[]) => {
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

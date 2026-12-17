import type { QueryVariableActual } from "@/modules/loads/types/queries";
import type {
  AC_400V_INCOMERS,
  AC_400V_PHASES,
  ATPX_FIELDS,
  BATTERY_PACK_FIELDS,
  BOILER_WATER_HEAT,
  DC_24V_POWER_SUPPLIES,
  DC_350V_CONVERTERS,
  pcmChargeControllerName,
  PVT_GROUP_NAMES,
  SHORE_CONVERTERS,
  SOLAR_CONVERTERS,
  THRUSTER_DRIVES,
} from "./queries";

/** A value as the MQTT GraphQL API serves it: null without a recent message. */
type Value<T> = { value: T } | null;

/** An atpx value as the MQTT GraphQL API serves it: null without a recent message. */
type AtpxValue = { atprocessor0: Value<number> } | null;

export type AtpxField = (typeof ATPX_FIELDS)[number];

export type BatteryPack =
  | {
      [Field in (typeof BATTERY_PACK_FIELDS)[number]]: Value<
        Field extends "charging" | "disCharging" ? boolean : number
      >;
    }
  | null;

export type ThrusterDrive = (typeof THRUSTER_DRIVES)[number];

export type SolarConverter = (typeof SOLAR_CONVERTERS)[number];

export type PvtGroup = (typeof PVT_GROUP_NAMES)[number];

/** A PCM module's charge (a ratio) and stored energy (J): null until THRS control anchors it. */
type PcmChargeController = { charge: Value<number | null>; energy: Value<number | null> } | null;

/** A heat exchange THRS control calculates, in W: null while any of its sensors is unknown. */
type HeatTransfer = { heat: Value<number | null> } | null;

export type QueryConningData = {
  atpx: { processed: Record<AtpxField, AtpxValue> | null } | null;
  marpower: {
    _45Battery: { pack: Record<string, BatteryPack> | null } | null;
    _45Dc700V: {
      dcSwitch: Record<
        string,
        { closed: Value<boolean>; dcvS0: Value<number>; dcvS1: Value<number> } | null
      > | null;
      shoreConverter: Record<
        (typeof SHORE_CONVERTERS)[number],
        {
          running: Value<boolean>;
          esiBatteryCurrent: Value<number>;
          esiBatteryVoltage: Value<number>;
        } | null
      > | null;
    } | null;
    _45Ac400V: {
      breaker: Record<
        (typeof AC_400V_INCOMERS)[number],
        Record<(typeof AC_400V_PHASES)[number], Value<number>> | null
      > | null;
    } | null;
    _45Dc350V: {
      dcDcConverter: Record<
        (typeof DC_350V_CONVERTERS)[number],
        { lvdcCurrent: Value<number> } | null
      > | null;
    } | null;
    _45Dc24V: {
      battery: { _14E2: { current: Value<number> } | null } | null;
      powerSupply: Record<
        (typeof DC_24V_POWER_SUPPLIES)[number],
        { current: Value<number> } | null
      > | null;
    } | null;
    _45Solar: {
      dcDcConverter: Record<SolarConverter, { hvdcPower: Value<number> } | null> | null;
    } | null;
    _150000Propulsion: Record<
      ThrusterDrive,
      { power: Value<number>; vpEnable: Value<boolean> } | null
    > | null;
  } | null;
  thrs: {
    controller: {
      dhw: Record<(typeof BOILER_WATER_HEAT)[number], HeatTransfer> | null;
      pcm:
        | (Record<ReturnType<typeof pcmChargeControllerName>, PcmChargeController> & {
            controlValues: { pcmModule1: { on: Value<boolean> } | null } | null;
          })
        | null;
      pvt: {
        automationMode: { mode: "MANUAL" | "AUTOMATIC" } | null;
        controlMode: Record<PvtGroup, { mode: string } | null> | null;
        pvtPcmHeat: HeatTransfer;
      } | null;
      thrusters: { thrustersPcmHeat: HeatTransfer } | null;
    } | null;
  } | null;
};

/** The Conning display's data from both APIs; each part is missing until its first read. */
export type ConningData = Partial<QueryConningData> & Partial<QueryVariableActual>;

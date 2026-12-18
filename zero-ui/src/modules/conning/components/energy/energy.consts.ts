import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { RiCheckLine } from "@remixicon/vue";
import { BATTERY_BANK_PACKS, PCM_MODULES } from "../../graphql/queries";
import { demoFrom, demoNumber, demoState, withDemo } from "../../lib/demo.utils";
import { withLive } from "../../lib/live.utils";
import {
  ac400VCurrent,
  batteriesChargingState,
  batteriesEnergy,
  batteriesStateOfCharge,
  dc24VCurrent,
  dc350VCurrent,
  dc700VCurrent,
  propulsionPower,
  solarPowerTotal,
} from "../../lib/marpower.utils";
import {
  heatRecoveryPower,
  heatStorageEnergy,
  heatStorageStateOfCharge,
} from "../../lib/thrs.utils";

/**
 * The scales are in the units the THRS fields use (J, W), so the renderers that show the values
 * also show the scales.
 */
const WATTHOUR = 3600; // J

/**
 * The battery banks' nominal capacity, from the yard's documents: 22 packs of three 80 kWh strings,
 * 5.28 MWh, where the design has 4.8 MWh. The lowest 15% is kept in reserve.
 */
const STRING_CAPACITY = 80e3 * WATTHOUR;
export const BATTERY_CAPACITY =
  Object.values(BATTERY_BANK_PACKS).reduce((strings, packs) => strings + packs * 3, 0) *
  STRING_CAPACITY;
export const BATTERY_RESERVE = 0.15;

/**
 * The heat storage's capacity as THRS control counts it: 7 kWh per PCM module, 28 kWh, where the
 * design has 80 kWh. The lowest 12% is kept in reserve.
 */
const PCM_MODULE_CAPACITY = 7e3 * WATTHOUR;
export const HEAT_STORAGE_CAPACITY = PCM_MODULES.length * PCM_MODULE_CAPACITY;
export const HEAT_STORAGE_RESERVE = 0.12;

/**
 * Each energy value reads from its own THRS placeholder field. The batteries, the solar arrays, the
 * propulsion and the circuit loads are live from MarPower, the heat storage and the heat recovery
 * power from THRS control; the total power and the time to full have no source yet, so they stay
 * placeholders outside the demo.
 */
const drivePlaceholder = () =>
  getField(SensorComponentType.PropulsionDrive, "propulsionDrive", "placeholder");
const electricalPlaceholder = () =>
  getField(SensorComponentType.Ugrid, "dcAcInverter", "placeholder");
const heatPlaceholder = () =>
  getField(SensorComponentType.HeatTransferDevice, "pcm", "placeholder");

const batteryStateOfCharge = withLive(
  withDemo(drivePlaceholder(), demoNumber(0.2, 0.95)),
  batteriesStateOfCharge,
);

export const BATTERY_SOURCES = {
  chargingState: withLive(
    withDemo(drivePlaceholder(), demoState(["charging", "discharging", "idle"])),
    batteriesChargingState,
  ),
  stateOfCharge: batteryStateOfCharge,
  energy: withLive(
    withDemo(
      drivePlaceholder(),
      demoFrom([batteryStateOfCharge], (soc) => soc * BATTERY_CAPACITY),
    ),
    batteriesEnergy,
  ),
  timeToFull: withDemo(drivePlaceholder(), demoNumber(30 * 60, 14 * 3600)), // s
};

/** Each circuit's load in A, live from MarPower. */
export const CIRCUIT_LOADS = [
  {
    circuit: "dc700",
    current: withLive(withDemo(electricalPlaceholder(), demoNumber(500, 1100)), dc700VCurrent),
  },
  {
    circuit: "ac400",
    current: withLive(withDemo(electricalPlaceholder(), demoNumber(50, 150)), ac400VCurrent),
  },
  {
    circuit: "dc350",
    current: withLive(withDemo(electricalPlaceholder(), demoNumber(20, 60)), dc350VCurrent),
  },
  {
    circuit: "dc24",
    current: withLive(withDemo(electricalPlaceholder(), demoNumber(20, 80)), dc24VCurrent),
  },
] as const;

export const BATTERY_CHARGING_BADGES = {
  charging: { variant: "constructive", icon: RiCheckLine },
  discharging: { variant: "warning", icon: undefined },
  idle: { variant: "secondary", icon: undefined },
} as const;

/** The scale of the power bars, as designed. */
export const POWER_MAX = 500e3; // W

/** The scale of the heat recovery bar; assumed, as the design gives none. */
export const HEAT_RECOVERY_POWER_MAX = 40e3; // W

const powerConsumption = withDemo(electricalPlaceholder(), demoNumber(-120e3, -20e3));
const powerGeneration = withDemo(electricalPlaceholder(), demoNumber(10e3, 150e3));

export const POWER_SOURCES = {
  net: withDemo(
    electricalPlaceholder(),
    demoFrom([powerGeneration, powerConsumption], (generated, consumed) => generated + consumed),
  ),
  consumption: powerConsumption,
  generation: powerGeneration,
};

export const POWER_GROUPS = [
  {
    group: "propulsion",
    scale: "generation",
    power: withLive(withDemo(drivePlaceholder(), demoNumber(-40e3, 80e3)), propulsionPower),
  },
  {
    group: "solar",
    scale: "generation",
    power: withLive(withDemo(electricalPlaceholder(), demoNumber(0, 100e3)), solarPowerTotal),
  },
  {
    group: "consumption",
    scale: "consumption",
    power: withDemo(electricalPlaceholder(), demoNumber(-120e3, -20e3)),
  },
] as const;

const heatStateOfCharge = withLive(
  withDemo(heatPlaceholder(), demoNumber(0.1, 1)),
  heatStorageStateOfCharge,
);

export const HEAT_RECOVERY_SOURCES = {
  stateOfCharge: heatStateOfCharge,
  energy: withLive(
    withDemo(
      heatPlaceholder(),
      demoFrom([heatStateOfCharge], (soc) => soc * HEAT_STORAGE_CAPACITY),
    ),
    heatStorageEnergy,
  ),
  power: withLive(withDemo(heatPlaceholder(), demoNumber(0, 40e3)), heatRecoveryPower),
};

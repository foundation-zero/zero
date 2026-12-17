import { gql } from "@urql/vue";
import type { Mast } from "../components/mast-base-loads";

/** The A+T processor's (atpx) values the Conning display shows, each under its atpx name. */
export const ATPX_FIELDS = [
  "trueWindDirDegt", // °, true north
  "trueWindAngle", // °, negative to port
  "trueWindSpeedKts",
  "appWindAngle", // °, negative to port
  "appWindSpeedKts",
  "headingDegt", // °, true north
  "gnssSogKts",
  "boatSpeedKts", // through the water
  "rudderAngleDeg",
  "heelAngleDeg",
  "waterTempDegc",
  "barometerMbar",
  "airTempDegc",
] as const;

/** The mast base loads' variables in the Loads API: the compression at each mast's foot (t). */
export const MAST_LOAD_VARIABLES = {
  mizzen: "mizzen-mast-compression-load",
  main: "main-mast-compression-load",
} as const satisfies Record<Mast, string>;

/** The main battery banks, `=05.41`–`=05.46`, with their number of packs of three strings. */
export const BATTERY_BANK_PACKS = { 41: 4, 42: 3, 43: 3, 44: 4, 45: 4, 46: 4 } as const;

/**
 * A pack's state of charge (%), whether it charges or discharges, its strings' energy (kWh), and its
 * power (kW, positive while it discharges).
 */
export const BATTERY_PACK_FIELDS = [
  "stateOfCharge",
  "charging",
  "disCharging",
  "energy1",
  "energy2",
  "energy3",
  "batteryPower",
] as const;

/** The ring's couplings, `=05.71`–`=05.78` (MDC CPL 01–08). */
export const RING_SWITCHES = [71, 72, 73, 74, 75, 76, 77, 78] as const;

/** The shore power converters' modules on the ring, `=07.11` and `=07.12`. */
export const SHORE_CONVERTERS = [
  "_07_11Tbc1A",
  "_07_11Tbc1B",
  "_07_12Tbc1A",
  "_07_12Tbc1B",
] as const;

/** The grid converters' incomers on the main AC panel's sections 1 and 3, `=10P0`. */
export const AC_400V_INCOMERS = ["_10P0_1_100Q01", "_10P0_3_300Q01"] as const;

/** The 400 V AC incomers' phase currents. */
export const AC_400V_PHASES = ["l1Current", "l2Current", "l3Current"] as const;

/** The 350 V DC/DC converters, aft `=02.71` and fwd `=02.72`. */
export const DC_350V_CONVERTERS = ["_02_71T101", "_02_71T102", "_02_72T101", "_02_72T102"] as const;

/** The 24 V power supplies of the service `=14E1` and emergency `=14E2` boards. */
export const DC_24V_POWER_SUPPLIES = [
  "_14E1_01V01",
  "_14E1_01V02",
  "_14E1_01V03",
  "_14E1_02V01",
  "_14E1_02V02",
  "_14E1_02V03",
  "_14E2_01V01",
  "_14E2_01V02",
  "_14E2_01V03",
  "_14E2_02V01",
  "_14E2_02V02",
] as const;

/** The solar arrays' DC/DC converters: the owners bimini's, and the main bimini's two. */
export const SOLAR_CONVERTERS = ["_04_31T101", "_04_32T101", "_04_32T102"] as const;

/** The PCM heat storage's modules, each with its own charge controller in THRS control. */
export const PCM_MODULES = [1, 2, 3, 4] as const;

/**
 * The heat THRS control's DHW module measures going into the boiler water: the exchangers from the
 * adsorption chiller, the HVAC, the DC and the drives circuits (which carry the shore power's heat
 * too), and the heat pump.
 */
export const BOILER_WATER_HEAT = [
  "dhwAdsorptionExchanger",
  "dhwHvacExchanger",
  "dhwDcExchanger",
  "dhwDrivesExchanger",
  "dhwHeatpumpHeat",
] as const;

/** The PVT groups, as THRS control names them. */
export const PVT_GROUP_NAMES = ["fwd", "aft", "owners"] as const;

/** The thrusters' drives, two to each: their power (kW) and whether they are enabled. */
export const THRUSTER_DRIVES = ["pcsFwdAra1", "pcsFwdAra2", "pcsAftAra1", "pcsAftAra2"] as const;

export const batteryPackName = (bank: keyof typeof BATTERY_BANK_PACKS, pack: number) =>
  `_05_${bank}_${pack}`;

export type RingSwitch = (typeof RING_SWITCHES)[number];

export type PcmModule = (typeof PCM_MODULES)[number];

export const pcmChargeControllerName = (module: PcmModule) =>
  `pcmModule${module}ChargeController` as const;

export const ringSwitchName = (coupling: RingSwitch) => `_05_${coupling}Q101`;

const BATTERY_PACK_NAMES = Object.entries(BATTERY_BANK_PACKS).flatMap(([bank, packs]) =>
  Array.from({ length: packs }, (_, index) =>
    batteryPackName(Number(bank) as keyof typeof BATTERY_BANK_PACKS, index + 1),
  ),
);

const values = (fields: readonly string[]) => fields.map((field) => `${field} { value }`).join(" ");

/**
 * Everything the Conning display reads live from the MQTT GraphQL API, in one request. A value
 * older than its topic's TTL comes back as null.
 */
export const CONNING_DATA = gql`
  query ConningData {
    atpx {
      processed {
        ${ATPX_FIELDS.map((field) => `${field} { atprocessor0 { value } }`).join("\n")}
      }
    }
    marpower {
      _45Battery {
        pack {
          ${BATTERY_PACK_NAMES.map((pack) => `${pack} { ${values(BATTERY_PACK_FIELDS)} }`).join("\n")}
        }
      }
      _45Dc700V {
        dcSwitch {
          ${RING_SWITCHES.map((coupling) => `${ringSwitchName(coupling)} { ${values(["closed", "dcvS0", "dcvS1"])} }`).join("\n")}
        }
        shoreConverter {
          ${SHORE_CONVERTERS.map((module) => `${module} { ${values(["running", "esiBatteryCurrent", "esiBatteryVoltage"])} }`).join("\n")}
        }
      }
      _45Ac400V {
        breaker {
          ${AC_400V_INCOMERS.map((incomer) => `${incomer} { ${values(AC_400V_PHASES)} }`).join("\n")}
        }
      }
      _45Dc350V {
        dcDcConverter {
          ${DC_350V_CONVERTERS.map((converter) => `${converter} { lvdcCurrent { value } }`).join("\n")}
        }
      }
      _45Dc24V {
        battery { _14E2 { current { value } } }
        powerSupply {
          ${DC_24V_POWER_SUPPLIES.map((supply) => `${supply} { current { value } }`).join("\n")}
        }
      }
      _45Solar {
        dcDcConverter {
          ${SOLAR_CONVERTERS.map((converter) => `${converter} { hvdcPower { value } }`).join("\n")}
        }
      }
      _150000Propulsion {
        ${THRUSTER_DRIVES.map((drive) => `${drive} { ${values(["power", "vpEnable"])} }`).join("\n")}
      }
    }
    thrs {
      controller {
        dhw {
          ${BOILER_WATER_HEAT.map((exchanger) => `${exchanger} { heat { value } }`).join("\n")}
        }
        pcm {
          ${PCM_MODULES.map((module) => `${pcmChargeControllerName(module)} { charge { value } energy { value } }`).join("\n")}
          controlValues { pcmModule1 { on { value } } }
        }
        pvt {
          automationMode { mode }
          controlMode { ${PVT_GROUP_NAMES.map((group) => `${group} { mode }`).join(" ")} }
          pvtPcmHeat { heat { value } }
        }
        thrusters {
          thrustersPcmHeat { heat { value } }
        }
      }
    }
  }
`;

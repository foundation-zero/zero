import { BOILER_WATER_HEAT, PCM_MODULES, pcmChargeControllerName } from "../graphql/queries";
import type { ConningData, PvtGroup } from "../graphql/queries.types";
import type { LiveValue } from "./live.utils";
import { allKnown, isNumber, sum } from "./totals.utils";

/**
 * The power of PCM module 1's electric heater, as THRS control counts it (PCM_HEATING_ELEMENT_POWER);
 * the other modules have none.
 */
const PCM_HEATER_POWER = 2800; // W

const negated = (value: unknown) => (isNumber(value) ? -value : undefined);

/**
 * A PVT group's mode, as THRS control's automatic controller sets it: unknown while the PVT runs
 * in manual, as in the THRS mimics.
 */
export const pvtGroupMode =
  (group: PvtGroup): LiveValue =>
  (data) => {
    const pvt = data?.thrs?.controller?.pvt;
    return pvt?.automationMode?.mode === "AUTOMATIC" ? pvt.controlMode?.[group]?.mode : undefined;
  };

/**
 * A value of every PCM module's charge controller, or undefined while any module's is unknown, as
 * a total over fewer modules would look right but be too low.
 */
const everyPcmModule = (data: ConningData | undefined, field: "charge" | "energy") =>
  allKnown(
    PCM_MODULES.map(
      (module) => data?.thrs?.controller?.pcm?.[pcmChargeControllerName(module)]?.[field]?.value,
    ),
  );

/** The heat storage's state of charge, as a ratio: the modules' mean, as they hold the same. */
export const heatStorageStateOfCharge: LiveValue = (data) => {
  const values = everyPcmModule(data, "charge");
  return values && sum(values) / values.length;
};

/** The energy in the heat storage's modules, in J. */
export const heatStorageEnergy: LiveValue = (data) => {
  const values = everyPcmModule(data, "energy");
  return values && sum(values);
};

/**
 * The heat recovered into the boiler water and the PCM, in W: what the producers, the adsorption
 * chiller, the HVAC and the heat pump deliver, and PCM module 1's heater while it is on. Heat a
 * producer gives off to sea or into its own loop doesn't count; a loss, such as the PVT cooling the
 * loop at night, lowers it.
 *
 * Unlike the other totals, it adds what is known: a part THRS control can't calculate for a moment,
 * such as the heat pump's heat while its valve moves, counts as nothing. It under-reports then,
 * rather than showing nothing; it is unknown only while no part is known.
 */
export const heatRecoveryPower: LiveValue = (data) => {
  const controller = data?.thrs?.controller;
  const parts = [
    ...BOILER_WATER_HEAT.map((exchanger) => controller?.dhw?.[exchanger]?.heat?.value),
    // THRS control measures the heat into the PCM on the PCM's side, where the water cools: it is
    // negative while the PCM takes heat in.
    negated(controller?.thrusters?.thrustersPcmHeat?.heat?.value),
    negated(controller?.pvt?.pvtPcmHeat?.heat?.value),
    // Only while on: its setting is known whether or not any heat is, so off would read as 0 W.
    controller?.pcm?.controlValues?.pcmModule1?.on?.value === true ? PCM_HEATER_POWER : undefined,
  ].filter(isNumber);
  return parts.length ? sum(parts) : undefined;
};

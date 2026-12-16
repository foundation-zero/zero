import { PCM_MODULES, pcmChargeControllerName } from "../graphql/queries";
import type { ConningData, PvtGroup } from "../graphql/queries.types";
import type { LiveValue } from "./live.utils";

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

const sum = (values: number[]) => values.reduce((total, value) => total + value, 0);

/**
 * A value of every PCM module's charge controller, or undefined while any module's is unknown, as
 * a total over fewer modules would look right but be too low.
 */
const everyPcmModule = (data: ConningData | undefined, field: "charge" | "energy") => {
  const values = PCM_MODULES.map(
    (module) => data?.thrs?.controller?.pcm?.[pcmChargeControllerName(module)]?.[field]?.value,
  );
  return values.every((value) => typeof value === "number") ? (values as number[]) : undefined;
};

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

import type { PvtGroup } from "../graphql/queries.types";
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

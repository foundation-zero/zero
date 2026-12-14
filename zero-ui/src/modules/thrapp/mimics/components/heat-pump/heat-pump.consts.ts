import { ModeBadgeMode } from "../mode-badge";

export const enum HeatPumpModes {
  Active = "active",
  Inactive = "inactive",
}

export const HEAT_PUMP_MODE_COLORS: Record<HeatPumpModes, ModeBadgeMode> = {
  [HeatPumpModes.Active]: ModeBadgeMode.Active,
  [HeatPumpModes.Inactive]: ModeBadgeMode.Idle,
};

/** The item key of each bit of a bit field the Termodinamica bridge's address map names. */
export type BitNames = Partial<Record<number, string>>;

/** A unit's communication status on the bridge (register 214 for the heat pump). */
export const HEAT_PUMP_STATUS_BITS: BitNames = {
  0: "heatPumpStatus.notConnected",
  1: "heatPumpStatus.connected",
  2: "heatPumpStatus.offline",
  3: "heatPumpStatus.inError",
};

/** The bridge's general active error (register 190); bits 2 to 14 are reserved or unused. */
export const HEAT_PUMP_ACTIVE_ERROR_BITS: BitNames = {
  0: "heatPumpActiveError.engineBoxError",
  1: "heatPumpActiveError.splitError",
  15: "heatPumpActiveError.cumulativeError",
};

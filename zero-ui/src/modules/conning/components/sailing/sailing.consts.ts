import { POSITIONS_WITH_SAILS } from "@/modules/loads/lib/consts.sails";
import { PositionId } from "@/modules/loads/types";
import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { demoNumber, demoState, withDemo } from "../../lib/demo.utils";
import { atpxValue, withLive } from "../../lib/live.utils";

/**
 * Each value reads from its own placeholder field. The weather is live from the A+T processor; the
 * sail set and the station in command have no source yet, so they stay placeholders outside the demo.
 */
const sailingPlaceholder = () =>
  getField(SensorComponentType.Temperature, "thrusters", "placeholder");

/** The sail set by mast, as in the design: a row per position, at most one sail set on each. */
export const SAIL_SET_GROUPS = [
  { group: "headsail", positions: [PositionId.ForeOuter, PositionId.ForeInner] },
  { group: "main", positions: [PositionId.Main] },
  { group: "mizzen", positions: [PositionId.Mizzen, PositionId.MizzenFore] },
] as const;

/** The sail set on a position, as a Loads sail id; the demo picks one of the position's sails. */
const sailSetSource = (position: PositionId) =>
  withDemo(sailingPlaceholder(), demoState(POSITIONS_WITH_SAILS[position]));

export const SAIL_SET_SOURCES = {
  [PositionId.Main]: sailSetSource(PositionId.Main),
  [PositionId.ForeInner]: sailSetSource(PositionId.ForeInner),
  [PositionId.ForeOuter]: sailSetSource(PositionId.ForeOuter),
  [PositionId.Mizzen]: sailSetSource(PositionId.Mizzen),
  [PositionId.MizzenFore]: sailSetSource(PositionId.MizzenFore),
};

export const STATIONS = ["port", "starboard"] as const;

export type Station = (typeof STATIONS)[number];

/** Which helm station is in command: "port" or "starboard". */
export const STATION_IN_COMMAND_SOURCE = withDemo(sailingPlaceholder(), demoState(STATIONS));

/** Temperatures in °C, the barometric pressure in hPa. */
export const WEATHER_SOURCES = {
  seaWaterTemperature: withLive(
    withDemo(sailingPlaceholder(), demoNumber(5, 25)),
    atpxValue("waterTempDegc"),
  ),
  barometricPressure: withLive(
    withDemo(sailingPlaceholder(), demoNumber(980, 1040)),
    atpxValue("barometerMbar"),
  ),
  outsideAirTemperature: withLive(
    withDemo(sailingPlaceholder(), demoNumber(0, 30)),
    atpxValue("airTempDegc"),
  ),
};

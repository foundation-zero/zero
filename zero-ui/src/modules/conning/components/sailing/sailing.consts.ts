import { POSITIONS_WITH_SAILS } from "@/modules/loads/lib/consts.sails";
import { PositionId } from "@/modules/loads/types";
import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { demoNumber, demoState, withDemo } from "../../lib/demo.utils";

/**
 * The sail set, the station in command and the weather aren't served yet (ZERO-2782), so each
 * value reads from its own placeholder field.
 */
const sailingPlaceholder = () =>
  getField(SensorComponentType.Temperature, "thrusters", "placeholder");

/** The sail set by mast, as in the design: a row per position, at most one sail set on each. */
export const SAIL_SET_GROUPS = [
  { group: "headsail", positions: [PositionId.ForeInner, PositionId.ForeOuter] },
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
  seaWaterTemperature: withDemo(sailingPlaceholder(), demoNumber(5, 25)),
  barometricPressure: withDemo(sailingPlaceholder(), demoNumber(980, 1040)),
  outsideAirTemperature: withDemo(sailingPlaceholder(), demoNumber(0, 30)),
};

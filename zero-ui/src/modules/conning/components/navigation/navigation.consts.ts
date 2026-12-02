import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";

/**
 * Wind, heading and speed come from NMEA, which the THRS bridge doesn't serve (ZERO-2782), so each
 * value reads from its own placeholder field until a navigation source exists.
 */
const navigationPlaceholder = () =>
  getField(SensorComponentType.Temperature, "thrusters", "placeholder");

export const NAVIGATION_SOURCES = {
  trueWindDirection: navigationPlaceholder(),
  trueWindAngle: navigationPlaceholder(),
  trueWindSpeed: navigationPlaceholder(),
  apparentWindAngle: navigationPlaceholder(),
  apparentWindSpeed: navigationPlaceholder(),
  heading: navigationPlaceholder(),
  bearing: navigationPlaceholder(),
  speedOverGround: navigationPlaceholder(),
  speedThroughWater: navigationPlaceholder(),
};

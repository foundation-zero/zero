import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { demoNumber, withDemo } from "../../lib/demo.utils";

/**
 * Wind, heading and speed come from NMEA, which the THRS bridge doesn't serve (ZERO-2782), so each
 * value reads from its own placeholder field until a navigation source exists. Demo angles are in
 * degrees, speeds in knots.
 */
const navigationPlaceholder = () =>
  getField(SensorComponentType.Temperature, "thrusters", "placeholder");

export const NAVIGATION_SOURCES = {
  trueWindDirection: withDemo(navigationPlaceholder(), demoNumber(0, 360)),
  trueWindAngle: withDemo(navigationPlaceholder(), demoNumber(0, 180)),
  trueWindSpeed: withDemo(navigationPlaceholder(), demoNumber(5, 30)),
  apparentWindAngle: withDemo(navigationPlaceholder(), demoNumber(-180, 180)),
  apparentWindSpeed: withDemo(navigationPlaceholder(), demoNumber(5, 35)),
  heading: withDemo(navigationPlaceholder(), demoNumber(0, 360)),
  bearing: withDemo(navigationPlaceholder(), demoNumber(0, 360)),
  speedOverGround: withDemo(navigationPlaceholder(), demoNumber(0, 15)),
  speedThroughWater: withDemo(navigationPlaceholder(), demoNumber(0, 15)),
};

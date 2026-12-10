import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { demoNumber, withDemo } from "../../lib/demo.utils";
import { atpxValue, withLive } from "../../lib/live.utils";

/**
 * Wind, heading and speed, live from the A+T processor. Angles are in degrees, speeds in knots. The
 * bearing has no source yet, so it stays a placeholder outside the demo.
 */
const navigationPlaceholder = () =>
  getField(SensorComponentType.Temperature, "thrusters", "placeholder");

export const NAVIGATION_SOURCES = {
  trueWindDirection: withLive(
    withDemo(navigationPlaceholder(), demoNumber(0, 360)),
    atpxValue("trueWindDirDegt"),
  ),
  trueWindAngle: withLive(
    withDemo(navigationPlaceholder(), demoNumber(-180, 180)),
    atpxValue("trueWindAngle"),
  ),
  trueWindSpeed: withLive(
    withDemo(navigationPlaceholder(), demoNumber(5, 30)),
    atpxValue("trueWindSpeedKts"),
  ),
  apparentWindAngle: withLive(
    withDemo(navigationPlaceholder(), demoNumber(-180, 180)),
    atpxValue("appWindAngle"),
  ),
  apparentWindSpeed: withLive(
    withDemo(navigationPlaceholder(), demoNumber(5, 35)),
    atpxValue("appWindSpeedKts"),
  ),
  heading: withLive(
    withDemo(navigationPlaceholder(), demoNumber(0, 360)),
    atpxValue("headingDegt"),
  ),
  bearing: withDemo(navigationPlaceholder(), demoNumber(0, 360)),
  speedOverGround: withLive(
    withDemo(navigationPlaceholder(), demoNumber(0, 15)),
    atpxValue("gnssSogKts"),
  ),
  speedThroughWater: withLive(
    withDemo(navigationPlaceholder(), demoNumber(0, 15)),
    atpxValue("boatSpeedKts"),
  ),
};

import { getAngleBetween } from "../compass";

/**
 * The bearing relative to the heading, from -180° to 180°: negative is to port, positive to
 * starboard. Unknown when either is.
 */
export function getRelativeBearing(
  bearing: number | undefined,
  heading: number | undefined,
): number | undefined {
  if (bearing === undefined || heading === undefined) return undefined;
  return getAngleBetween(heading, bearing);
}

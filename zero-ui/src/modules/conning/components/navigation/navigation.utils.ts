/**
 * The bearing relative to the heading, from -180° to 180°: negative is to port, positive to
 * starboard. Unknown when either is; the values come untyped from their `SensorValue`s.
 */
export function getRelativeBearing(bearing: unknown, heading: unknown): number | undefined {
  if (typeof bearing !== "number" || typeof heading !== "number") return undefined;

  const relative = ((((bearing - heading) % 360) + 540) % 360) - 180;
  return relative === -180 ? 180 : relative;
}

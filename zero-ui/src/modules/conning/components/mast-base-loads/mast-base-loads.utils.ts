import { MAST_BASE_LOADS } from "./mast-base-loads.consts";

const { arrowHead, waterline } = MAST_BASE_LOADS;

/** The corners of an arrowhead whose tip touches the waterline at `x`. */
export function getArrowHeadPoints(x: number): string {
  const base = waterline - arrowHead.length;
  return `${x - arrowHead.width / 2},${base} ${x + arrowHead.width / 2},${base} ${x},${waterline}`;
}

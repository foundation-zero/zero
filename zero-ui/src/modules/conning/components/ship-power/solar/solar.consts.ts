import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { demoNumber, withDemo } from "../../../lib/demo.utils";
import type { SolarArrayPlace, SolarBiminiPlace, SolarPoint } from "./solar.types";

/**
 * A PVT panel as designed, a 27 × 36 tile: the panel, the pipes carrying its heat away beneath
 * the cells, and the lines between its cells.
 */
export const SOLAR_PANEL = {
  width: 27,
  height: 36,
  panel: { inset: 0.25, width: 26.5, height: 35.5, stroke: 0.5 },
  heat: {
    width: 0.75,
    path: "M3.97 0.5V30.99M10.32 5.01V30.76M16.68 5.01V30.76M23.03 5.01V35.5M7.14 30.98V5.04M13.5 30.98V5.04M19.86 30.98V5.04M7.14 5.05C7.14 4.04 7.85 3.22 8.73 3.22C9.61 3.22 10.32 4.04 10.32 5.05M13.5 5.05C13.5 4.04 14.21 3.22 15.09 3.22C15.97 3.22 16.68 4.04 16.68 5.05M19.85 5.05C19.85 4.04 20.57 3.22 21.44 3.22C22.32 3.22 23.03 4.04 23.03 5.05M3.96 30.74C3.96 31.75 4.68 32.57 5.55 32.57C6.43 32.57 7.14 31.75 7.14 30.74M10.32 30.74C10.32 31.75 11.03 32.57 11.91 32.57C12.79 32.57 13.5 31.75 13.5 30.74M16.68 30.74C16.68 31.75 17.39 32.57 18.27 32.57C19.15 32.57 19.86 31.75 19.86 30.74",
  },
  cells: {
    width: 0.4,
    rows: [2.92, 5.93, 8.94, 11.95, 14.97, 17.98, 20.99, 24, 27.01, 29.95, 32.89],
    columns: [2.71, 5.71, 8.71, 11.71, 14.71, 17.71, 20.71, 23.71],
    from: 0.5,
  },
} as const;

/**
 * How strongly a bimini's panels show: faintly while their array gives no power, as designed at
 * the most it can give.
 */
export const SOLAR_PANEL_OPACITY = { min: 0.1, max: 0.5 } as const;

/** A solar converter's icon as designed, drawn in a 48 × 47.77 box. */
export const SOLAR_ICON = {
  width: 48,
  height: 47.77,
  path: "M39.6406 11.943L44.4414 35.8291H3.55859L8.35938 11.943H39.6406ZM19.3203 31.8481H28.6797L28.1523 28.3647H19.8477L19.3203 31.8481ZM32.7227 31.8481H39.5625L38.8594 28.3647H32.1953L32.7227 31.8481ZM8.4375 31.8481H15.2773L15.8047 28.3647H9.14062L8.4375 31.8481ZM31.5977 24.3837H38.0625L37.5586 21.8956H31.2227L31.5977 24.3837ZM20.4453 24.3837H27.5547L27.1797 21.8956H20.8203L20.4453 24.3837ZM9.9375 24.3837H16.4023L16.7773 21.8956H10.4414L9.9375 24.3837ZM30.6211 17.9146H36.7617L36.3594 15.9241H30.3203L30.6211 17.9146ZM21.4219 17.9146H26.5781L26.2773 15.9241H21.7227L21.4219 17.9146ZM11.2383 17.9146H17.3789L17.6797 15.9241H11.6406L11.2383 17.9146Z",
} as const;

/** A dashed line as designed: 1 wide, dashes and gaps of 4, ending in a dot on the hull. */
export const SOLAR_LINE = { width: 1, dash: 4, dashOffset: 2, dotRadius: 2.67 } as const;

/**
 * A solar array's power. Not served yet (ZERO-2782): each array has its own placeholder source,
 * with a demo value up to the most it can give.
 */
const powerSource = (peakPower: number) =>
  withDemo(
    getField(SensorComponentType.Ugrid, "dcAcInverter", "placeholder"),
    demoNumber(0, peakPower),
  );

/** The main bimini's 19.5 kW, split evenly over its two converters. */
const MAIN_ARRAY_PEAK_POWER = 19.5e3 / 2;

const OWNERS_ARRAY = {
  array: "owners",
  peakPower: 4.8e3,
  icon: { x: 169.33, y: 888.76 },
  stub: { x: 192.46, from: 881.8, to: 898.72 },
  line: [
    [192.46, 750.42],
    [272.05, 750.42],
  ],
  label: { x: 193, y: 930.49 },
  chip: { x: 191.5, y: 965.4 },
  power: powerSource(4.8e3),
} as const satisfies SolarArrayPlace;

const MAIN_AFT_ARRAY = {
  array: "aft",
  part: { y: 69.31, height: 69.31 },
  peakPower: MAIN_ARRAY_PEAK_POWER,
  icon: { x: 345.5, y: 889.76 },
  stub: { x: 369.5, from: 882.79, to: 899.71 },
  line: [
    [369.5, 612.49],
    [341.64, 612.49],
  ],
  label: { x: 369.5, y: 936.84 },
  chip: { x: 369.5, y: 966.39 },
  power: powerSource(MAIN_ARRAY_PEAK_POWER),
} as const satisfies SolarArrayPlace;

const MAIN_FWD_ARRAY = {
  array: "fwd",
  part: { y: 0, height: 69.31 },
  peakPower: MAIN_ARRAY_PEAK_POWER,
  icon: { x: 424.95, y: 888.76 },
  stub: { x: 448.95, from: 881.8, to: 898.72 },
  line: [
    [448.95, 548.91],
    [341.64, 548.91],
  ],
  label: { x: 448.95, y: 935.84 },
  chip: { x: 448.95, y: 965.4 },
  power: powerSource(MAIN_ARRAY_PEAK_POWER),
} as const satisfies SolarArrayPlace;

/**
 * The three solar arrays, from port to starboard along the bottom: the owners bimini's (4.8 kW),
 * and the main bimini's aft and forward halves, each on its own converter. Each `line` runs on from
 * the top of its stub, on the ring, to the side of the bimini it comes from.
 */
export const SOLAR_ARRAYS = [OWNERS_ARRAY, MAIN_AFT_ARRAY, MAIN_FWD_ARRAY] as const;

/**
 * The two biminis' outlines, as drawn in the design: the owners bimini aft, over the owners'
 * cockpit (PV.SYS.01), and the main bimini amidships (PV.SYS.02), with the arrays on each. Their
 * panels lie across them in tiles of 35 × 26.
 */
export const SOLAR_BIMINIS: readonly SolarBiminiPlace[] = [
  {
    bimini: "owners",
    x: 272.32,
    y: 715.55,
    width: 52.1,
    path: "M15.3895 73.6124L25.9931 73.6124L26.1142 73.6124L36.8932 73.6124C42.336 73.6124 46.9554 69.5628 47.7451 64.0991L49.8179 49.7589L51.0195 32.2947L51.6041 17.5104C51.9057 9.88428 47.3849 2.89974 39.9645 1.64649C36.0592 0.98693 31.3656 0.486374 26.1142 0.486374L25.9931 0.486374C20.7934 0.486374 16.1404 0.977143 12.2582 1.6271C4.75388 2.88348 0.20043 9.855 0.501099 17.4578L1.08785 32.2947L2.28947 49.7589L4.35648 64.0594C5.1491 69.5431 9.84883 73.6124 15.3895 73.6124Z",
    panels: "matrix(0 -26.2641 35.0188 0 0.2004 73.6124)",
    arrays: [OWNERS_ARRAY],
  },
  {
    bimini: "main",
    x: 249.95,
    y: 518.1,
    width: 96.35,
    path: "M0.821637 32.9883L1.97976 60.3608L4.16656 93.2346L7.48405 116.974C9.15807 128.954 19.7016 137.473 31.7968 137.571C36.8132 137.611 41.9665 137.796 48.3286 138.133C54.7464 137.793 59.9343 137.608 64.9923 137.57C77.0163 137.479 87.4984 128.958 89.1727 116.977L92.4906 93.2346L94.6774 60.3608L95.8316 33.0807C96.3428 20.9977 90.5381 9.095 79.1136 5.33868C69.0999 2.0462 58.3626 0.490127 48.3286 0.486374C38.2966 0.490128 27.5615 2.04556 17.5495 5.3367C6.10953 9.09725 0.312591 20.9569 0.821637 32.9883Z",
    panels: "matrix(0 -26.2641 35.0188 0 0.3126 138.133)",
    arrays: [MAIN_AFT_ARRAY, MAIN_FWD_ARRAY],
  },
];

/** The dashed lines from beside the ring to the hull's sides, fore and aft, as designed. */
export const SOLAR_SIDE_LINES = [
  [
    [57.19, 155.69],
    [229.23, 155.69],
    [229.23, 240.98],
    [259.62, 240.98],
  ],
  [
    [535.2, 155.69],
    [363.16, 155.69],
    [363.16, 240.98],
    [332.77, 240.98],
  ],
  [
    [58.78, 448.08],
    [139.71, 448.08],
    [139.71, 681.22],
    [248.94, 681.22],
  ],
  [
    [58.78, 820.18],
    [139.91, 820.18],
    [139.91, 681.44],
    [248.94, 681.44],
  ],
  [
    [540.25, 479.7],
    [473.88, 479.7],
    [473.88, 681.22],
    [342.3, 681.22],
  ],
  [
    [532.46, 820.18],
    [468.22, 820.18],
    [468.22, 681.44],
    [342.3, 681.44],
  ],
] as const satisfies readonly (readonly SolarPoint[])[];

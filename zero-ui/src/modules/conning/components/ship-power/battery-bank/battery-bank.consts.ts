import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { demoNumber, demoState, withDemo } from "../../../lib/demo.utils";
import { withLive } from "../../../lib/live.utils";
import {
  bankChargingState,
  bankStateOfCharge,
  type BatteryBank,
} from "../../../lib/marpower.utils";
import type { BatteryChargingState } from "../../energy";
import type { LevelBarScale } from "../../level-bar";
import type { BatteryBankPlace } from "./battery-bank.types";

/**
 * A battery bank's state of charge (a ratio) and whether it charges, live from its packs in
 * MarPower. Each has its own placeholder source with a demo value.
 */
const bankSources = (bank: BatteryBank) => ({
  stateOfCharge: withLive(
    withDemo(
      getField(SensorComponentType.Temperature, "thrusters", "placeholder"),
      demoNumber(0.15, 0.95),
    ),
    bankStateOfCharge(bank),
  ),
  chargingState: withLive(
    withDemo(
      getField(SensorComponentType.Temperature, "thrusters", "placeholder"),
      demoState(["charging", "discharging", "idle"]),
    ),
    bankChargingState(bank),
  ),
});

/**
 * The six main battery banks, `=05.41`–`=05.46` (M BAT CONV 01–06 on the single line), with their
 * number of 80 kWh battery strings. Each card's top left corner is at `x`, `y`; its connection to
 * the ring at `connection`, pointing towards the ring on the bank's `side`; its dashed `line` from
 * beside the card to the hull, or to the corner of the line of the bank it `joins`, which carries
 * both on to the hull. Unlike the design, the port amidships bank's line starts level with the
 * starboard one's, beside its card rather than above it, and the aft banks' lines join the
 * amidships ones' instead of running just beside them. The numbers follow the yard's documents
 * rather than the design: 41 and 42 are aft to starboard, 43 and 44 aft to port.
 */
export const BATTERY_BANKS: readonly BatteryBankPlace[] = [
  {
    bank: 45,
    strings: 12,
    side: "port",
    x: 0,
    y: 18.03,
    connection: { x: 53.45, y: 54.84 },
    line: [
      [57.19, 155.69],
      [229.23, 155.69],
      [229.23, 240.98],
      [259.62, 240.98],
    ],
    ...bankSources(45),
  },
  {
    bank: 44,
    strings: 12,
    side: "port",
    x: 0,
    y: 455,
    connection: { x: 53.45, y: 567.39 },
    line: [
      [58.78, 479.7],
      [139.71, 479.7],
      [139.71, 681.22],
      [248.94, 681.22],
    ],
    ...bankSources(44),
  },
  {
    bank: 43,
    strings: 9,
    side: "port",
    x: 0,
    y: 727,
    connection: { x: 53.45, y: 828.15 },
    line: [
      [58.78, 820.18],
      [139.71, 820.18],
      [139.71, 681.22],
    ],
    joins: 44,
    ...bankSources(43),
  },
  {
    bank: 46,
    strings: 12,
    side: "starboard",
    x: 539,
    y: 18.03,
    connection: { x: 510, y: 54.84 },
    line: [
      [535.2, 155.69],
      [363.16, 155.69],
      [363.16, 240.98],
      [332.77, 240.98],
    ],
    ...bankSources(46),
  },
  {
    bank: 41,
    strings: 12,
    side: "starboard",
    x: 539,
    y: 455,
    connection: { x: 511, y: 567.39 },
    line: [
      [540.25, 479.7],
      [473.88, 479.7],
      [473.88, 681.22],
      [342.3, 681.22],
    ],
    ...bankSources(41),
  },
  {
    bank: 42,
    strings: 9,
    side: "starboard",
    x: 539,
    y: 727,
    connection: { x: 511, y: 828.15 },
    line: [
      [532.46, 820.18],
      [473.88, 820.18],
      [473.88, 681.22],
    ],
    joins: 41,
    ...bankSources(42),
  },
];

/**
 * A bank's connection as drawn for a bank to port, 29 × 21.4: the line to the ring, an arrow
 * towards the ring above it (the bank supplies) and one towards the bank below it (it charges).
 */
export const BATTERY_CONNECTION = {
  width: 29.02,
  height: 21.4,
  line: "M1 10.792L28.0181 10.792",
  supplying:
    "M4.12402 2.38675H3.62402V3.38675H4.12402V2.88675V2.38675ZM4.12402 2.88675V3.38675H20.3936V2.88675V2.38675H4.12402V2.88675ZM24.8936 2.88675L19.8936 -2.14577e-06V5.7735L24.8936 2.88675Z",
  charging:
    "M24.8936 18.083H25.3936V19.083H24.8936V18.583V18.083ZM24.8936 18.583V19.083H8.62402V18.583V18.083H24.8936V18.583ZM4.12402 18.583L9.12402 15.6963V21.4698L4.12402 18.583Z",
} as const;

/**
 * A bank's bar is coloured by what it does: generation while it charges, consumption while it
 * supplies, and the net colour while it is idle or its state isn't known.
 */
export const BATTERY_BANK_SCALES: Record<BatteryChargingState, LevelBarScale> = {
  charging: "generation",
  discharging: "consumption",
  idle: "netto",
};

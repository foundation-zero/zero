import { BitNames } from "./heat-pump.consts";

const REGISTER_BITS = 16;

/** The bits set in a Modbus register's `value`, each by its name, or its number without one. */
export const setBits = (value: number, names: BitNames): (string | number)[] =>
  Array.from({ length: REGISTER_BITS }, (_, bit) => bit)
    .filter((bit) => (value & (1 << bit)) !== 0)
    .map((bit) => names[bit] ?? bit);

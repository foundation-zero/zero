import { formatNumber } from "@common/lib/utils";

const formatScaleNumber = formatNumber(0, { maximumFractionDigits: 2 });

/** A point on a bar's scale, such as "0.72 MWh": whole where it can be, at most two decimals. */
export const formatScaleValue = (value: number, unit: string) =>
  `${formatScaleNumber(value)} ${unit}`;

/** Power in kW, signed: generation is positive, consumption negative. */
export const formatSignedPower = formatNumber(0, { signDisplay: "exceptZero" });

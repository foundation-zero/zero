import { formatNumber } from "@common/lib/utils";

/** A point on a bar's scale, such as 0.72 or 80: whole where it can be, at most two decimals. */
export const formatScaleNumber = formatNumber(0, { maximumFractionDigits: 2 });

/** Power in kW, signed: generation is positive, consumption negative. */
export const formatSignedPower = formatNumber(0, { signDisplay: "exceptZero" });

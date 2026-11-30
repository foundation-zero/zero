import { formatNumber, type NumberFormatter } from "@common/lib/utils";

// Missing values show as a dash, as in the THRS mimics.
const MISSING = "-";

/** Puts the unit after a value, with a space unless the unit starts with a percent sign. */
export const withUnit = (text: string, unit?: string) => {
  if (!unit) return text;
  return unit.startsWith("%") ? `${text}${unit}` : `${text} ${unit}`;
};

/**
 * Formats a value with fixed decimals and no grouping (1000 A), followed by its unit. A signed
 * value shows + or - unless it is zero.
 */
export function formatConningValue(
  fractionDigits: number,
  { signed = false, unit }: { signed?: boolean; unit?: string } = {},
): NumberFormatter {
  const format = formatNumber(fractionDigits, {
    useGrouping: false,
    ...(signed && { signDisplay: "exceptZero" }),
  });
  return (value, locale) => withUnit(format(value, locale), unit);
}

/** What a missing value shows: a dash, followed by its unit. */
export const formatMissingValue = (unit?: string) => withUnit(MISSING, unit);

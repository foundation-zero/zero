export const sum = (values: number[]) => values.reduce((total, value) => total + value, 0);

export const isNumber = (value: unknown): value is number => typeof value === "number";

/** The values, or undefined while any is unknown, as a total over fewer would look right but be too low. */
export const allKnown = (values: unknown[]) => (values.every(isNumber) ? values : undefined);

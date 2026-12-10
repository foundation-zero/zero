/** Where the stripes of a pattern tile run: one every `gap`, the first a unit in from the top. */
export function getStripeRows(height: number, gap: number): number[] {
  return Array.from({ length: height / gap }, (_, row) => 1 + row * gap);
}

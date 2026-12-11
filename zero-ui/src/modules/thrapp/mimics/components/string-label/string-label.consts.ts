export const FIGMA_URL =
  "https://www.figma.com/design/DDNAUHsV56fQMTh3Ej76gL/App-screens---On-board-monitoring?node-id=11633-15985";

/** Compact shows the primary value on the name's row; default stacks it with the other two. */
export const StringLabelSize = {
  Compact: "compact",
  Default: "default",
} as const;
export type StringLabelSize = (typeof StringLabelSize)[keyof typeof StringLabelSize];

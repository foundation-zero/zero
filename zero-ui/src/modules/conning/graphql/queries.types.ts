import type { ATPX_FIELDS } from "./queries";

/** An atpx value as the MQTT GraphQL API serves it: null without a recent message. */
type AtpxValue = { atprocessor0: { value: number } | null } | null;

export type AtpxField = (typeof ATPX_FIELDS)[number];

export type QueryConningData = {
  atpx: { processed: Record<AtpxField, AtpxValue> | null } | null;
};

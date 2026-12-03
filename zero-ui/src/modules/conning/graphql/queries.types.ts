/** An atpx value as the MQTT GraphQL API serves it: null without a recent message. */
type AtpxValue = { atprocessor0: { value: number } | null } | null;

export type QueryAtpxGauges = {
  atpx: {
    processed: {
      rudderAngleDeg: AtpxValue;
      heelAngleDeg: AtpxValue;
    } | null;
  } | null;
};

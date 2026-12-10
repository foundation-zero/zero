import { Alarm, Sail, Variable } from ".";
import { SailId } from "../lib/consts.sails";
import type { RiggingLoadField } from "../lib/fiber-optics.utils";

export type QueryVariables<T extends keyof Variable> = {
  variables: Pick<Variable, "id" | T>[];
};

export type QueryVariableActual = QueryVariables<"actual">;
export type QueryVariableDefinition = QueryVariables<"variable">;
export type QueryLoadCase = {
  id: string;
  name: string;
  awa: number;
  aws: number;
  heel: number;
  twa: number;
  tws: number;
};

export type QueryVariableReference = QueryVariables<"reference"> & {
  loadCase: QueryLoadCase | null;
};

export type QuerySails = {
  sails: Sail<SailId>[];
};

export type QueryAlarms = {
  alarms: Alarm[];
};

/** An atpx value as the MQTT GraphQL API serves it: null without a recent message. */
type AtpxValue = { atprocessor0: { value: number } | null } | null;

export type QueryApparentWind = {
  atpx: {
    processed: {
      appWindAngle: AtpxValue;
      appWindSpeedKts: AtpxValue;
    } | null;
  } | null;
};

/** The rigging loads fiber optics measures; null once the adapter has sent none for 30 s. */
export type QueryRiggingLoads = {
  fiberOptics: { values: Record<RiggingLoadField, number | null> | null } | null;
};

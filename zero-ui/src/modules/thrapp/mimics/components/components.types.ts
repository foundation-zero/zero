import { Ratio } from "@/modules/thrapp/types/thrs";
import { Ref } from "vue";
import { ComponentOrientation, HeatingState, MimicComponentState } from "./components.consts";

export interface MimicComponentBaseProps {
  orientation?: ComponentOrientation;
  rotation?: Ratio;
  state?: MimicComponentState;
}

export interface MimicComponentProps {
  baseOrientation?: ComponentOrientation;
  id?: string;
  x?: number | string;
  y?: number | string;
  width: number;
  height: number;
}

export interface MimicComponentContext {
  stateColor: Ref<string>;
  state: Ref<MimicComponentState | undefined>;
  strokeWidth: Ref<number>;
  rotationDegrees: Ref<number>;
}

/** The heating states that grade heat from low to high, as on the bimini overlay and its heat pipes. */
export type HeatingLevel =
  | HeatingState.HeatingLow
  | HeatingState.HeatingMedium
  | HeatingState.HeatingHigh;

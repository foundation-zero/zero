import { MimicComponentType } from "@/modules/thrapp/types";
import { Ref } from "vue";
import { RegisterField } from "../../data";
import { BiminiLayer, BiminiOverlay, STRING_COLOUR_CLASSES } from "./bimini-view.consts";

export type BiminiViewState = {
  overlay: BiminiOverlay;
  layers: Record<BiminiLayer, boolean>;
};

export type BiminiViewContext = {
  overlay: Ref<BiminiOverlay>;
  isLayerVisible: (layer: BiminiLayer) => boolean;
  setLayer: (layer: BiminiLayer, visible: boolean) => void;
  /** The string under the pointer, whose parts are outlined in its colour. */
  focusedString: Ref<PvtStringField | undefined>;
};

export type PvtStringField = RegisterField<MimicComponentType.PvtString>;

/** What a string measures, for its place on the heat scale of an overlay. */
export type StringReading = {
  field: PvtStringField;
  /** Heat in W. */
  heat?: number;
  /** Heat in W at which all panels of the string are at their peak. */
  peakHeat: number;
  flow?: number;
  temperature?: number;
};

/** The colour of a string, one of the six string tokens. */
export type StringColour = keyof typeof STRING_COLOUR_CLASSES;

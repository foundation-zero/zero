import { ADSORPTION_MIMIC_DATA } from "./adsorption";
import { DC_MIMIC_DATA } from "./dc";
import { DHW_MIMIC_DATA } from "./dhw";
import { DRIVES_MIMIC_DATA } from "./drives";
import { PCM_MIMIC_DATA } from "./pcm";
import { PVT_MIMIC_DATA } from "./pvt";
import { THRUSTERS_MIMIC_DATA } from "./thrusters";

export const MIMIC_DATA = {
  adsorption: ADSORPTION_MIMIC_DATA,
  dc: DC_MIMIC_DATA,
  dhw: DHW_MIMIC_DATA,
  drives: DRIVES_MIMIC_DATA,
  pcm: PCM_MIMIC_DATA,
  pvt: PVT_MIMIC_DATA,
  thrusters: THRUSTERS_MIMIC_DATA,
};

export const YARD_TAG_KEY = /^\d+(-\d+)*$/;

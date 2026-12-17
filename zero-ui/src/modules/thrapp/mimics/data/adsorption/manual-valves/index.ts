import { MimicComponentType } from "@/modules/thrapp/types";
import { toFieldsMap } from "../../../modules";
import { toManualValve } from "../../helpers";

const manualValveTags = [
  "1170-02",
  "1171-01",
  "1171-02",
  "1173-01",
  "1173-02",
  "1172-01",
  "1172-02",
  "1172-03",
  "1172-04",
  "1170-08",
  "1167-12",
  "1168-21",
  "1175",
  "1168-20",
];

export const ADSORPTION_MANUAL_VALVE_DATA = toFieldsMap({
  [MimicComponentType.ManualValve]: Object.fromEntries(
    manualValveTags.map((tag) => [tag, toManualValve(tag)]),
  ),
});

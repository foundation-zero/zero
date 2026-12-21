import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { MimicComponentType } from "../../../../types";
import { toFieldsMap } from "../../../modules";
import { getField } from "../../../providers";
import { toMixValve } from "../../helpers";

export const PVT_MIX_VALVE_DATA = toFieldsMap({
  [MimicComponentType.MixValve]: {
    "1044-01": toMixValve({
      controls: {
        valve: getField(ControlComponentType.Valve, "pvt", "pvtMixMainFwd"),
      },
      source: getField(SensorComponentType.Valve, "pvt", "pvtMixMainFwd"),
    }),
    "1044-02": toMixValve({
      controls: {
        valve: getField(ControlComponentType.Valve, "pvt", "pvtMixMainAft"),
      },
      source: getField(SensorComponentType.Valve, "pvt", "pvtMixMainAft"),
    }),
    "1043-01": toMixValve({
      controls: {
        valve: getField(ControlComponentType.Valve, "pvt", "pvtMixOwners"),
      },
      source: getField(SensorComponentType.Valve, "pvt", "pvtMixOwners"),
    }),
    "1047-02": toMixValve({
      controls: {
        valve: getField(ControlComponentType.Valve, "pvt", "pvtMixExchanger"),
      },
      source: getField(SensorComponentType.Valve, "pvt", "pvtMixExchanger"),
    }),
  },
});

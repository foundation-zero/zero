import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { getField } from "../../../providers";
import { toMixValve } from "../../helpers";

export default toMixValve(
  {
    controls: {
      valve: getField(ControlComponentType.Valve, "thrusters", "thrustersMixExchanger"),
    },
    source: getField(SensorComponentType.Valve, "thrusters", "thrustersMixExchanger"),
  },
  { componentType: "Mix valve" },
);

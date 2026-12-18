import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { toFlowControlValve } from "../../helpers";

import { getField } from "../../../providers";

export default toFlowControlValve(
  {
    controls: {
      valve: getField(ControlComponentType.Valve, "dhw", "dhwFlowcontrolDrives"),
    },
    source: getField(SensorComponentType.Valve, "dhw", "dhwFlowcontrolDrives"),
  },
  { componentType: "Flow control valve DN 20" },
);

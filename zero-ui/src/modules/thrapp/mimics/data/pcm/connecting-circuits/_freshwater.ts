import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { getField } from "../../../providers";
import { toConnectingCircuit } from "../../helpers";

export default toConnectingCircuit(
  {
    custom: {
      circuitName: "Fresh water",
      inverted: true,
      unmeasuredFlow: true,
      heatDescription: "pcmFreshwaterHeat",
    },
    source: getField(SensorComponentType.HeatTransferDevice, "pcm", "pcmFreshwaterHeat"),
  },
  { componentType: "Fresh water loop" },
);

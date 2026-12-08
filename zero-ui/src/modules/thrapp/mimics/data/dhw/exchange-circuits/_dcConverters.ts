import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { getField } from "../../../providers";
import { toExchangeCircuit } from "../../helpers";

export default toExchangeCircuit({
  custom: {
    circuitName: "DC converters",
    modeModule: "dc",
  },
  source: getField(SensorComponentType.HeatTransferDevice, "dc", "dcDhwExchanger"),
});

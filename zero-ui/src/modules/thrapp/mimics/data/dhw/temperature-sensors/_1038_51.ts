import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { toTemperatureSensor } from "../../helpers";

import { getField } from "../../../providers";

export default toTemperatureSensor(
  {
    source: getField(SensorComponentType.Temperature, "dhw", "dhwTemperatureAdsorptionReturn"),
    sensors: {
      actuator: getField(SensorComponentType.Valve, "dhw", "dhwFlowcontrolDc"),
    },
  },
  { componentType: "Temperature sensor Pt100 RTD" },
);

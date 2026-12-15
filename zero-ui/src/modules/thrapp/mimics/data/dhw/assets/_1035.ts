import { MQTT_TOPICS } from "@/modules/thrapp/lib/definitions.generated";
import {
  ControlComponentType,
  ParametersType,
  SensorComponentType,
} from "@/modules/thrapp/types/thrs";
import { MimicComponentType } from "../../../../types";
import { toInstance } from "../../../modules";
import { fieldTooltip } from "../../../modules/shared";
import { getField } from "../../../providers";
import { pumpFlowController } from "../controllers";

export default toInstance<MimicComponentType.HeatPump>({
  controls: {
    heatpump: getField(ControlComponentType.Heatpump, "dhw", "placeholder"),
  },
  controllerState: { controller: pumpFlowController },
  source: getField(SensorComponentType.HeatPump, "dhw", "heatPump"),
  custom: { controller: pumpFlowController },
  parameters: {
    temperatureSetpoint: getField(ParametersType.Temperature, "dhw", "heatpumpTemperatureSetpoint"),
  },
  sensors: {
    heatTransfer: getField(SensorComponentType.HeatTransferDevice, "dhw", "dhwHeatpumpHeat"),
  },
  get tooltip() {
    return fieldTooltip(this.source, {
      title: "Heat pump",
      componentType: "Heat pump",
      // thrs-control's name for it, which its heat transfer's graph is named after
      technicalName: "dhw-heatpump",
      mqttTopic: MQTT_TOPICS.heatPump,
    });
  },
});

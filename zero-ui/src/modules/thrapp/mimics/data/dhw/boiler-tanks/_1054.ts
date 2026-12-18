import { ParametersType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { MimicComponentType } from "../../../../types";
import { toInstance } from "../../../modules";

import { getCustomField, getField } from "../../../providers";
import { boostingSupply, controller, parameters, tooltip } from "./shared";

export default toInstance<MimicComponentType.BoilerTank>({
  custom: {
    tankStateField: "tank2State",
  },
  controls: {},
  controllerState: {
    controller,
  },
  parameters: {
    ...parameters,
    enabled: getField(ParametersType.Enabled, "dhw", "tank2Enabled"),
  },
  source: getCustomField("dhw", {
    title: "Tank 2",
    yardTag: "1054",
    technicalName: "hot-water-tank-2",
  }),
  sensors: {
    boostingSupply,
    level: getField(SensorComponentType.Level, "dhw", "dhwLevelTank2"),
    levelSwitch: getField(SensorComponentType.LevelSwitch, "dhw", "dhwLevelSwitchTank2"),
    temperature: getField(SensorComponentType.Temperature, "dhw", "dhwTemperatureTank2"),
    boostSupplyValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank2BoostingSupply"),
    boostReturnValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank2BoostingReturn"),
    supplyValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank2Inlet"),
    dischargeValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank2Outlet"),
  },
  get tooltip() {
    return tooltip(this.source);
  },
});

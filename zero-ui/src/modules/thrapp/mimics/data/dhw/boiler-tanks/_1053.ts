import { ParametersType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { MimicComponentType } from "../../../../types";
import { toInstance } from "../../../modules";

import { getCustomField, getField } from "../../../providers";
import { boostingSupply, controller, parameters, tooltip } from "./shared";

export default toInstance<MimicComponentType.BoilerTank>({
  custom: {
    tankStateField: "tank1State",
  },
  controls: {},
  controllerState: {
    controller,
  },
  parameters: {
    ...parameters,
    enabled: getField(ParametersType.Enabled, "dhw", "tank1Enabled"),
  },
  source: getCustomField("dhw", {
    title: "Tank 1",
    yardTag: "1053",
    technicalName: "hot-water-tank-1",
  }),
  sensors: {
    boostingSupply,
    level: getField(SensorComponentType.Level, "dhw", "dhwLevelTank1"),
    levelSwitch: getField(SensorComponentType.LevelSwitch, "dhw", "dhwLevelSwitchTank1"),
    temperature: getField(SensorComponentType.Temperature, "dhw", "dhwTemperatureTank1"),
    boostSupplyValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank1BoostingSupply"),
    boostReturnValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank1BoostingReturn"),
    supplyValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank1Inlet"),
    dischargeValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank1Outlet"),
  },
  get tooltip() {
    return tooltip(this.source);
  },
});

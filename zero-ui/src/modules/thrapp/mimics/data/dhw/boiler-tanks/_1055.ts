import { ParametersType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { MimicComponentType } from "../../../../types";
import { toInstance } from "../../../modules";

import { getCustomField, getField } from "../../../providers";
import { boostingSupply, controller, parameters, tooltip } from "./shared";

export default toInstance<MimicComponentType.BoilerTank>({
  custom: {
    tankStateField: "tank3State",
  },
  controls: {},
  controllerState: {
    controller,
  },
  parameters: {
    ...parameters,
    enabled: getField(ParametersType.Enabled, "dhw", "tank3Enabled"),
  },
  source: getCustomField("dhw", {
    title: "Tank 3",
    yardTag: "1055",
    technicalName: "hot-water-tank-3",
  }),
  sensors: {
    boostingSupply,
    level: getField(SensorComponentType.Level, "dhw", "dhwLevelTank3"),
    levelSwitch: getField(SensorComponentType.LevelSwitch, "dhw", "dhwLevelSwitchTank3"),
    temperature: getField(SensorComponentType.Temperature, "dhw", "dhwTemperatureTank3"),
    boostSupplyValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank3BoostingSupply"),
    boostReturnValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank3BoostingReturn"),
    supplyValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank3Inlet"),
    dischargeValve: getField(SensorComponentType.Valve, "dhw", "dhwSwitchTank3Outlet"),
  },
  get tooltip() {
    return tooltip(this.source);
  },
});

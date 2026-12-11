import { MimicComponentType } from "@/modules/thrapp/types";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { toFieldsMap } from "../../../modules";
import { getField } from "../../../providers";
import { toConnectingCircuit, toExchangeCircuit, toSeawaterCircuit } from "../../helpers";

export const DRIVES_EXCHANGE_CIRCUIT_DATA = toFieldsMap({
  [MimicComponentType.SeawaterCircuit]: {
    seawater: toSeawaterCircuit({
      custom: { circuitName: "Seawater" },
      source: getField(SensorComponentType.Temperature, "seaWaterCold", "waterTempDegc"),
    }),
  },
  [MimicComponentType.ExchangeCircuit]: {
    domesticHotWater: toExchangeCircuit(
      {
        custom: { circuitName: "Domestic Hot Water", modeModule: "dhw" },
        source: getField(SensorComponentType.HeatTransferDevice, "dhw", "dhwDrivesExchanger"),
      },
      { componentType: "Domestic Hot Water loop" },
    ),
  },
  // The shore power converters as their sub-mimic sees them.
  [MimicComponentType.ConnectingCircuit]: {
    shorepower: toConnectingCircuit(
      {
        custom: { circuitName: "Drives shore power", modeModule: "drives", inverted: true },
        source: getField(SensorComponentType.HeatTransferDevice, "drives", "drivesShorepowerHeat"),
      },
      { componentType: "Shore power loop" },
    ),
  },
});

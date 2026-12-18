import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { MimicComponentType } from "../../../../types";
import { toHeatExchanger } from "../../helpers";

import { HeatExchangerPortOrientation } from "../../../components/heat-exchanger";
import { getField } from "../../../providers";
import { DHW_EXCHANGE_CIRCUIT_DATA } from "../exchange-circuits";

export default toHeatExchanger(
  {
    custom: {
      sideA: HeatExchangerPortOrientation.Side,
      sideB: HeatExchangerPortOrientation.Top,
      exchangeCircuit:
        DHW_EXCHANGE_CIRCUIT_DATA[MimicComponentType.ExchangeCircuit].highTempLoop.source,
    },
    source: getField(SensorComponentType.HeatTransferDevice, "dhw", "dhwConsumersExchanger"),
  },
  { title: "Heat Exchanger", componentType: "Heat Exchanger" },
);

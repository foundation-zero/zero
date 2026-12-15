import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { ValvePortName } from "../../components/actuated-valve";
import { useFlowing, useFlowRate, useValveOpen } from "../../components/flow";
import { getField } from "../../providers";

/**
 * Which stretches of the adsorption chiller's circuits carry water, from their flows and valves:
 * the hot (high temperature), waste (medium temperature) and cooling (low temperature) circuits.
 * A stretch with a flow sensor of its own shows on that sensor rather than on its valve, which can
 * stand open while no water passes.
 */
export const useAdsorptionFlows = () => {
  const hotFlowing = useFlowing([
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowHot"),
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowHt"),
  ]);
  // 1058-02 measures all of the hot circuit's water; 1058-09 only its share through the exchanger.
  const hotRate = useFlowRate([
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowHot"),
  ]);

  // 1058-09 measures the water through the HT exchanger; 1046-02 sends the rest of the chiller's
  // return straight back to its supply (B).
  const throughHotExchanger = useFlowing([
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowHt"),
  ]);
  const hotBypassOpen = useValveOpen(
    getField(SensorComponentType.Valve, "adsorption", "adsorptionMixHot"),
    ValvePortName.B,
  );

  const wasteFlowing = useFlowing([
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowWaste"),
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowDhw"),
  ]);
  // 1059 measures all of the waste circuit's water; 1058-10 only its share through the DHW.
  const wasteRate = useFlowRate([
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowWaste"),
  ]);

  // 1058-10 measures the waste heat going through the DHW exchanger; 1062-03 sends it straight
  // back.
  const throughDhwExchanger = useFlowing([
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowDhw"),
  ]);
  const wasteBypassOpen = useValveOpen(
    getField(SensorComponentType.Valve, "adsorption", "adsorptionFlowcontrolWaste"),
  );

  // 1047-01 takes the waste supply past the seawater exchanger (A) or through it (B).
  const mixWaste = getField(SensorComponentType.Valve, "adsorption", "adsorptionMixWaste");
  const seawaterBypassOpen = useValveOpen(mixWaste, ValvePortName.A);
  const seawaterOpen = useValveOpen(mixWaste, ValvePortName.B);

  const coolingFlow = getField(SensorComponentType.Flow, "cooling", "coolingFlowAdsorption");
  const coolingFlowing = useFlowing([coolingFlow]);
  const coolingRate = useFlowRate([coolingFlow]);

  // A circuit takes the colour of where its heat goes: the hot circuit heats up through its
  // exchanger or warms up past it, the waste circuit gives its heat to the DHW or keeps it.
  const hotColour = computed(() =>
    throughHotExchanger.value ? "text-flows-heat-high" : "text-flows-use-high",
  );
  const wasteColour = computed(() =>
    throughDhwExchanger.value ? "text-flows-use-high" : "text-flows-heat-medium",
  );

  return {
    hotFlowing,
    hotRate,
    hotColour,
    throughHotExchanger,
    hotBypassOpen,
    wasteFlowing,
    wasteRate,
    wasteColour,
    throughDhwExchanger,
    wasteBypassOpen,
    seawaterBypassOpen,
    seawaterOpen,
    coolingFlowing,
    coolingRate,
  };
};

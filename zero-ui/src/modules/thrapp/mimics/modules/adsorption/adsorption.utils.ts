import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { ValvePortName } from "../../components/actuated-valve";
import { useFlowing, useValveOpen } from "../../components/flow";
import { getField } from "../../providers";

/**
 * Which stretches of the adsorption chiller's circuits carry water, from their flows and valves:
 * the hot (high temperature), waste (medium temperature) and cooling (low temperature) circuits.
 */
export const useAdsorptionFlows = () => {
  const hotFlowing = useFlowing([
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowHot"),
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowHt"),
  ]);

  // 1046-02 takes the hot supply from the HT exchanger (A) or straight from the chiller's
  // return (B).
  const mixHot = getField(SensorComponentType.Valve, "adsorption", "adsorptionMixHot");
  const hotExchangerOpen = useValveOpen(mixHot, ValvePortName.A);
  const hotBypassOpen = useValveOpen(mixHot, ValvePortName.B);

  const wasteFlowing = useFlowing([
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowWaste"),
    getField(SensorComponentType.Flow, "adsorption", "adsorptionFlowDhw"),
  ]);

  // 1187-01 lets the waste heat through the DHW exchanger; 1062-03 sends it straight back.
  const dhwOpen = useValveOpen(
    getField(SensorComponentType.Valve, "adsorption", "adsorptionSwitchDhw"),
  );
  const wasteBypassOpen = useValveOpen(
    getField(SensorComponentType.Valve, "adsorption", "adsorptionFlowcontrolWaste"),
  );

  // 1047-01 takes the waste supply past the seawater exchanger (A) or through it (B).
  const mixWaste = getField(SensorComponentType.Valve, "adsorption", "adsorptionMixWaste");
  const seawaterBypassOpen = useValveOpen(mixWaste, ValvePortName.A);
  const seawaterOpen = useValveOpen(mixWaste, ValvePortName.B);

  const coolingFlowing = useFlowing([
    getField(SensorComponentType.Flow, "cooling", "coolingFlowAdsorption"),
  ]);

  // A circuit takes the colour of where its heat goes: the hot circuit heats up through its
  // exchanger or warms up past it, the waste circuit gives its heat to the DHW or keeps it.
  const hotColour = computed(() =>
    hotExchangerOpen.value ? "text-flows-heat-high" : "text-flows-use-high",
  );
  const wasteColour = computed(() =>
    dhwOpen.value ? "text-flows-use-high" : "text-flows-heat-medium",
  );

  return {
    hotFlowing,
    hotColour,
    hotExchangerOpen,
    hotBypassOpen,
    wasteFlowing,
    wasteColour,
    dhwOpen,
    wasteBypassOpen,
    seawaterBypassOpen,
    seawaterOpen,
    coolingFlowing,
  };
};

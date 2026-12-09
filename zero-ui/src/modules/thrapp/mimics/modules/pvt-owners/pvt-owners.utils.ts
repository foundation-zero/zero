import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed, reactive } from "vue";
import { ValvePortName } from "../../components/actuated-valve";
import { useFlowing, useValveOpen } from "../../components/flow";
import { getField } from "../../providers";

/**
 * Which strings of the owners bimini carry water, from their flows. The bimini circulates while
 * any of its strings does. It takes the colour of where its water goes: to the PCM while 1043-01
 * takes the strings' supply from it (A), otherwise only back to the strings to warm up.
 */
export const usePvtOwnersFlows = () => {
  const string1 = getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString1");
  const string2 = getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString2");
  const string3 = getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString3");
  const string4 = getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString4");
  const string5 = getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString5");
  const string6 = getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString6");

  const strings = reactive({
    1: useFlowing([string1]),
    2: useFlowing([string2]),
    3: useFlowing([string3]),
    4: useFlowing([string4]),
    5: useFlowing([string5]),
    6: useFlowing([string6]),
  });
  const flowing = useFlowing([string1, string2, string3, string4, string5, string6]);

  const pcmOpen = useValveOpen(
    getField(SensorComponentType.Valve, "pvt", "pvtMixOwners"),
    ValvePortName.A,
  );

  return {
    strings,
    flowing,
    colour: computed(() =>
      pcmOpen.value ? "stroke-flows-use-medium" : "stroke-flows-heat-medium",
    ),
    headerColour: computed(() =>
      pcmOpen.value ? "fill-flows-use-arrow" : "fill-flows-heat-arrow",
    ),
  };
};

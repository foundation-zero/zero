import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed, reactive } from "vue";
import { ValvePortName } from "../../components/actuated-valve";
import { FlowField, useFlowing, useValveOpen } from "../../components/flow";
import { getField, ModuleField } from "../../providers";

/**
 * A bank of strings carries water while any of its strings does. Its group's mix valve takes the
 * strings' supply from the PCM on A, so the bank's water then goes to the PCM; otherwise it only
 * warms up.
 */
const usePvtBankFlows = (strings: FlowField[], mix: ModuleField<SensorComponentType.Valve>) => {
  const flowing = useFlowing(strings);
  const pcmOpen = useValveOpen(mix, ValvePortName.A);

  return reactive({
    flowing,
    colour: computed(() =>
      pcmOpen.value ? "stroke-flows-use-medium" : "stroke-flows-heat-medium",
    ),
    headerColour: computed(() =>
      pcmOpen.value ? "fill-flows-use-arrow" : "fill-flows-heat-arrow",
    ),
  });
};

/** Which strings of the main bimini carry water, from their flows, and the colour of each bank. */
export const usePvtMainFlows = () => {
  const string1_1 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString1_1");
  const string1_2 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString1_2");
  const string2_1 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString2_1");
  const string2_2 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString2_2");
  const string3 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString3");
  const string4 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString4");
  const string5_1 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString5_1");
  const string5_2 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString5_2");
  const string6_1 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString6_1");
  const string6_2 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString6_2");
  const string7_1 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString7_1");
  const string7_2 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString7_2");
  const string8_1 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString8_1");
  const string8_2 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString8_2");
  const string9 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString9");
  const string10 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString10");
  const string11_1 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString11_1");
  const string11_2 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString11_2");
  const string12 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString12");
  const string13 = getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString13");

  // A string of two parallel panels (x.1 and x.2) carries water on its trunk while either does.
  const strings = reactive({
    1: useFlowing([string1_1, string1_2]),
    "1.1": useFlowing([string1_1]),
    "1.2": useFlowing([string1_2]),
    2: useFlowing([string2_1, string2_2]),
    "2.1": useFlowing([string2_1]),
    "2.2": useFlowing([string2_2]),
    3: useFlowing([string3]),
    4: useFlowing([string4]),
    5: useFlowing([string5_1, string5_2]),
    "5.1": useFlowing([string5_1]),
    "5.2": useFlowing([string5_2]),
    6: useFlowing([string6_1, string6_2]),
    "6.1": useFlowing([string6_1]),
    "6.2": useFlowing([string6_2]),
    7: useFlowing([string7_1, string7_2]),
    "7.1": useFlowing([string7_1]),
    "7.2": useFlowing([string7_2]),
    8: useFlowing([string8_1, string8_2]),
    "8.1": useFlowing([string8_1]),
    "8.2": useFlowing([string8_2]),
    9: useFlowing([string9]),
    10: useFlowing([string10]),
    11: useFlowing([string11_1, string11_2]),
    "11.1": useFlowing([string11_1]),
    "11.2": useFlowing([string11_2]),
    12: useFlowing([string12]),
    13: useFlowing([string13]),
  });

  const aft = usePvtBankFlows(
    [
      string1_1,
      string1_2,
      string2_1,
      string2_2,
      string3,
      string4,
      string5_1,
      string5_2,
      string6_1,
      string6_2,
    ],
    getField(SensorComponentType.Valve, "pvt", "pvtMixMainAft"),
  );
  const fwd = usePvtBankFlows(
    [
      string7_1,
      string7_2,
      string8_1,
      string8_2,
      string9,
      string10,
      string11_1,
      string11_2,
      string12,
      string13,
    ],
    getField(SensorComponentType.Valve, "pvt", "pvtMixMainFwd"),
  );

  return { strings, aft, fwd };
};

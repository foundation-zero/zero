import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed, reactive } from "vue";
import { ValvePortName } from "../../components/actuated-valve";
import { FlowField, useFlowing, useFlowRate, useValveOpen } from "../../components/flow";
import { getField, ModuleField } from "../../providers";

/**
 * Which stretches of a PVT group carry water. The group circulates while any of its strings
 * carries flow, and its mix valve mixes their return back into their supply (B). Its water only
 * reaches the PCM while its recovery flow sensor measures it: the mix valve can be open on A while
 * the PCM takes no water.
 */
const usePvtGroupFlows = (
  strings: FlowField[],
  recovery: FlowField,
  mix: ModuleField<SensorComponentType.Valve>,
) => {
  const flowing = useFlowing(strings);
  const recoveryFlowing = useFlowing([recovery]);
  const recirculationOpen = useValveOpen(mix, ValvePortName.B);
  const recovers = computed(() => flowing.value && recoveryFlowing.value);

  return reactive({
    flowing,
    rate: useFlowRate(strings),
    recovers,
    recirculates: computed(() => flowing.value && recirculationOpen.value),
    // The strings' water takes the colour of where it goes: to the PCM, or back to the strings.
    returnColour: computed(() =>
      recovers.value ? "stroke-flows-use-medium" : "stroke-flows-heat-low",
    ),
    supplyColour: computed(() =>
      recovers.value ? "stroke-flows-use-low" : "stroke-flows-heat-low",
    ),
  });
};

/** Which stretches of the PVT circuit carry water, from its flows and its valves. */
export const usePvtFlows = () => {
  const fwd = usePvtGroupFlows(
    [
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString7_1"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString7_2"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString8_1"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString8_2"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString9"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString10"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString11_1"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString11_2"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString12"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString13"),
    ],
    getField(SensorComponentType.Flow, "pvt", "pvtFlowMainFwdRecovery"),
    getField(SensorComponentType.Valve, "pvt", "pvtMixMainFwd"),
  );
  const aft = usePvtGroupFlows(
    [
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString1_1"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString1_2"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString2_1"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString2_2"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString3"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString4"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString5_1"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString5_2"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString6_1"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowMainString6_2"),
    ],
    getField(SensorComponentType.Flow, "pvt", "pvtFlowMainAftRecovery"),
    getField(SensorComponentType.Valve, "pvt", "pvtMixMainAft"),
  );
  const owners = usePvtGroupFlows(
    [
      getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString1"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString2"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString3"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString4"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString5"),
      getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersString6"),
    ],
    getField(SensorComponentType.Flow, "pvt", "pvtFlowOwnersRecovery"),
    getField(SensorComponentType.Valve, "pvt", "pvtMixOwners"),
  );

  const flowing = computed(() => fwd.flowing || aft.flowing || owners.flowing);
  // All of the circuit's water runs through the groups' strings.
  const rate = computed(() => fwd.rate + aft.rate + owners.rate);
  const recovers = computed(() => fwd.recovers || aft.recovers || owners.recovers);
  // AFT's and the owners' return reach the PCM over the same riser, as FWD's and AFT's supply
  // leave the owners' supply over another.
  const aftOrOwnersRecover = computed(() => aft.recovers || owners.recovers);
  const fwdOrAftRecover = computed(() => fwd.recovers || aft.recovers);

  // 1047-02 sends the supply from the PCM past the seawater exchanger (A) or through it (B).
  const mixExchanger = getField(SensorComponentType.Valve, "pvt", "pvtMixExchanger");
  const bypassOpen = useValveOpen(mixExchanger, ValvePortName.A);
  const exchangerOpen = useValveOpen(mixExchanger, ValvePortName.B);
  const pastExchanger = computed(() => recovers.value && bypassOpen.value);
  const throughExchanger = computed(() => recovers.value && exchangerOpen.value);

  return {
    rate,
    fwd,
    aft,
    owners,
    flowing,
    recovers,
    aftOrOwnersRecover,
    fwdOrAftRecover,
    pastExchanger,
    throughExchanger,
  };
};

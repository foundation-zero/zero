import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed, reactive, toRefs } from "vue";
import { ValvePortName } from "../../components/actuated-valve";
import { FlowField, useFlowing, useFlowRate, useValveOpen } from "../../components/flow";
import { getField, ModuleField } from "../../providers";

/**
 * Which stretches of a converter group carry water. The group's water goes to the ring while its
 * return flow sensor measures it: its mix valve can be open on A while the ring takes no water.
 * The mix valve feeds the converters with the group's own return on B, which warms them up.
 */
const useConverterGroupFlows = (
  flows: FlowField[],
  returnFlow: FlowField,
  mix: ModuleField<SensorComponentType.Valve>,
) => {
  const flowing = useFlowing(flows);
  const returnFlowing = useFlowing([returnFlow]);
  const warmupOpen = useValveOpen(mix, ValvePortName.B);
  const toRing = computed(() => flowing.value && returnFlowing.value);
  const warmsUp = computed(() => flowing.value && warmupOpen.value);

  // While a group keeps some of its return, its own lines take the colour of its warmup.
  const supplyColour = computed(() =>
    warmsUp.value ? "stroke-flows-heat-high" : "stroke-flows-use-medium",
  );
  const returnColour = computed(() =>
    warmsUp.value ? "stroke-flows-heat-high" : "stroke-flows-use-high",
  );

  return reactive({ flowing, toRing, warmsUp, supplyColour, returnColour });
};

/** A converter group of the DC converters' cooling circuit. */
export type DcGroup = "aft" | "ugrid" | "fwd";

/** Each group's branch flow sensors, from the top converter's branch down as the mimics draw them. */
const GROUP_FLOWS: Record<DcGroup, FlowField[]> = {
  aft: [
    getField(SensorComponentType.Flow, "dc", "dcFlowAft4"),
    getField(SensorComponentType.Flow, "dc", "dcFlowAft3"),
    getField(SensorComponentType.Flow, "dc", "dcFlowAft2"),
    getField(SensorComponentType.Flow, "dc", "dcFlowAft1"),
  ],
  ugrid: [
    getField(SensorComponentType.Flow, "dc", "dcFlowUgrid2"),
    getField(SensorComponentType.Flow, "dc", "dcFlowUgrid1"),
  ],
  fwd: [
    getField(SensorComponentType.Flow, "dc", "dcFlowFwd2"),
    getField(SensorComponentType.Flow, "dc", "dcFlowFwd1"),
  ],
};

const GROUP_RETURN_FLOWS: Record<DcGroup, FlowField> = {
  aft: getField(SensorComponentType.Flow, "dc", "dcFlowAftReturn"),
  ugrid: getField(SensorComponentType.Flow, "dc", "dcFlowUgridReturn"),
  fwd: getField(SensorComponentType.Flow, "dc", "dcFlowFwdReturn"),
};

const GROUP_MIXES: Record<DcGroup, ModuleField<SensorComponentType.Valve>> = {
  aft: getField(SensorComponentType.Valve, "dc", "dcMixAft"),
  ugrid: getField(SensorComponentType.Valve, "dc", "dcMixUgrid"),
  fwd: getField(SensorComponentType.Valve, "dc", "dcMixFwd"),
};

const useGroupFlows = (group: DcGroup) =>
  useConverterGroupFlows(GROUP_FLOWS[group], GROUP_RETURN_FLOWS[group], GROUP_MIXES[group]);

/**
 * Which stretches of a converter group's own mimic carry water. Each converter's branch shows
 * while its flow sensor measures water; `branches` runs from the top converter down.
 */
export const useDcGroupFlows = (group: DcGroup) => {
  const flows = GROUP_FLOWS[group];
  const { flowing, supplyColour, returnColour } = toRefs(useGroupFlows(group));
  const branchesFlowing = flows.map((flow) => useFlowing([flow]));
  const branches = computed(() => branchesFlowing.map((branch) => branch.value));
  const rate = useFlowRate(flows);

  return { flowing, rate, branches, supplyColour, returnColour };
};

/** Which stretches of the DC converters' cooling circuit carry water, from its flows and valves. */
export const useDcFlows = () => {
  const aft = useGroupFlows("aft");
  const ugrid = useGroupFlows("ugrid");
  const fwd = useGroupFlows("fwd");

  const flowing = computed(() => aft.flowing || ugrid.flowing || fwd.flowing);
  // All of the circuit's water passes one of the converters' branch flow sensors.
  const rate = useFlowRate([...GROUP_FLOWS.aft, ...GROUP_FLOWS.ugrid, ...GROUP_FLOWS.fwd]);
  const ringFlows = computed(() => aft.toRing || ugrid.toRing || fwd.toRing);

  // 1058-04 measures the ring's water through the DHW heat exchanger; 1046-04 sends the rest back
  // past it (B).
  const recoveryFlowing = useFlowing([getField(SensorComponentType.Flow, "dc", "dcFlowRecovery")]);
  const recirculationOpen = useValveOpen(
    getField(SensorComponentType.Valve, "dc", "dcMixRecovery"),
    ValvePortName.B,
  );
  const recovers = computed(() => ringFlows.value && recoveryFlowing.value);
  const recirculates = computed(() => ringFlows.value && recirculationOpen.value);

  // 1046-05 dumps the ring's heat through the seawater heat exchanger (B) or sends it past (A).
  const mixExchanger = getField(SensorComponentType.Valve, "dc", "dcMixExchanger");
  const bypassOpen = useValveOpen(mixExchanger, ValvePortName.A);
  const exchangerOpen = useValveOpen(mixExchanger, ValvePortName.B);
  const bypassesExchanger = computed(() => ringFlows.value && bypassOpen.value);
  const dumpsHeat = computed(() => ringFlows.value && exchangerOpen.value);

  return {
    flowing,
    rate,
    aft,
    ugrid,
    fwd,
    ringFlows,
    recovers,
    recirculates,
    bypassesExchanger,
    dumpsHeat,
  };
};

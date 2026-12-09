import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed, reactive } from "vue";
import { ValvePortName } from "../../components/actuated-valve";
import { FlowField, useFlowing, useValveOpen } from "../../components/flow";
import { getField, ModuleField } from "../../providers";

/**
 * Which stretches of a converter group carry water. A group's mix valve feeds its converters from
 * the ring (A) or with the group's own return (B), which warms the converters up.
 */
const useConverterGroupFlows = (
  flows: FlowField[],
  mix: ModuleField<SensorComponentType.Valve>,
) => {
  const flowing = useFlowing(flows);
  const ringOpen = useValveOpen(mix, ValvePortName.A);
  const warmupOpen = useValveOpen(mix, ValvePortName.B);
  const toRing = computed(() => flowing.value && ringOpen.value);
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

/** Which stretches of the DC converters' cooling circuit carry water, from its flows and valves. */
export const useDcFlows = () => {
  const aft = useConverterGroupFlows(
    [
      getField(SensorComponentType.Flow, "dc", "dcFlowAft1"),
      getField(SensorComponentType.Flow, "dc", "dcFlowAft2"),
      getField(SensorComponentType.Flow, "dc", "dcFlowAft3"),
      getField(SensorComponentType.Flow, "dc", "dcFlowAft4"),
    ],
    getField(SensorComponentType.Valve, "dc", "dcMixAft"),
  );
  const ugrid = useConverterGroupFlows(
    [
      getField(SensorComponentType.Flow, "dc", "dcFlowUgrid1"),
      getField(SensorComponentType.Flow, "dc", "dcFlowUgrid2"),
    ],
    getField(SensorComponentType.Valve, "dc", "dcMixUgrid"),
  );
  const fwd = useConverterGroupFlows(
    [
      getField(SensorComponentType.Flow, "dc", "dcFlowFwd1"),
      getField(SensorComponentType.Flow, "dc", "dcFlowFwd2"),
    ],
    getField(SensorComponentType.Valve, "dc", "dcMixFwd"),
  );

  const flowing = computed(() => aft.flowing || ugrid.flowing || fwd.flowing);
  const ringFlows = computed(() => aft.toRing || ugrid.toRing || fwd.toRing);

  // 1046-04 sends the ring through the DHW heat exchanger (A) or back past it (B).
  const mixRecovery = getField(SensorComponentType.Valve, "dc", "dcMixRecovery");
  const recoveryOpen = useValveOpen(mixRecovery, ValvePortName.A);
  const recirculationOpen = useValveOpen(mixRecovery, ValvePortName.B);
  const recovers = computed(() => ringFlows.value && recoveryOpen.value);
  const recirculates = computed(() => ringFlows.value && recirculationOpen.value);

  // 1046-05 dumps the ring's heat through the seawater heat exchanger (B) or sends it past (A).
  const mixExchanger = getField(SensorComponentType.Valve, "dc", "dcMixExchanger");
  const bypassOpen = useValveOpen(mixExchanger, ValvePortName.A);
  const exchangerOpen = useValveOpen(mixExchanger, ValvePortName.B);
  const bypassesExchanger = computed(() => ringFlows.value && bypassOpen.value);
  const dumpsHeat = computed(() => ringFlows.value && exchangerOpen.value);

  return {
    flowing,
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

import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { ValvePortName } from "../../components/actuated-valve";
import { useFlowing, useFlowRate, usePumpOn, useValveOpen } from "../../components/flow";
import { getField } from "../../providers";

/**
 * Which stretches of the drives circuit carry water. A stretch with a flow sensor of its own shows
 * on that sensor: the shore power converters, each prop drive and the DHW exchanger. The rest
 * follows the valves and pumps.
 */
export const useDrivesFlows = () => {
  const shorepowerFlow = getField(SensorComponentType.Flow, "drives", "drivesFlowShorepower");
  const aft1Flow = getField(SensorComponentType.Flow, "drives", "drivesFlowPropdriveAft1");
  const aft2Flow = getField(SensorComponentType.Flow, "drives", "drivesFlowPropdriveAft2");
  const fwd1Flow = getField(SensorComponentType.Flow, "drives", "drivesFlowPropdriveFwd1");
  const fwd2Flow = getField(SensorComponentType.Flow, "drives", "drivesFlowPropdriveFwd2");

  // Every way round the circuit passes the shore power converters or a prop drive.
  const consumerFlows = [shorepowerFlow, aft1Flow, aft2Flow, fwd1Flow, fwd2Flow];
  const flowing = useFlowing(consumerFlows);
  const rate = useFlowRate(consumerFlows);

  const shorepower = useFlowing([shorepowerFlow]);
  const aft1 = useFlowing([aft1Flow]);
  const aft2 = useFlowing([aft2Flow]);
  const fwd1 = useFlowing([fwd1Flow]);
  const fwd2 = useFlowing([fwd2Flow]);
  const aft = computed(() => aft1.value || aft2.value);
  const fwd = computed(() => fwd1.value || fwd2.value);
  const propulsion = computed(() => aft.value || fwd.value);
  const aftOrShorepower = computed(() => aft.value || shorepower.value);

  // 1046-01 sends the supply past the seawater exchanger (A) or through it to dump heat (B).
  const mixExchanger = getField(SensorComponentType.Valve, "drives", "drivesMixExchanger");
  const heatDumpBypassed = useValveOpen(mixExchanger, ValvePortName.A);
  const dumpsHeat = useValveOpen(mixExchanger, ValvePortName.B);

  // 1058-03 measures the return through the DHW exchanger; 1046-03 takes the rest past it (B).
  const recoveryFlowing = useFlowing([
    getField(SensorComponentType.Flow, "drives", "drivesFlowRecovery"),
  ]);
  const recovers = computed(() => flowing.value && recoveryFlowing.value);
  const recoveryBypassed = useValveOpen(
    getField(SensorComponentType.Valve, "drives", "drivesMixRecovery"),
    ValvePortName.B,
  );

  const pump1On = usePumpOn(getField(ControlComponentType.Pump, "drives", "drivesPump1"));
  const pump2On = usePumpOn(getField(ControlComponentType.Pump, "drives", "drivesPump2"));

  return {
    flowing,
    rate,
    pump1On,
    pump2On,
    heatDumpBypassed,
    dumpsHeat,
    aftOrShorepower,
    shorepower,
    aft,
    aft1,
    aft2,
    fwd,
    fwd1,
    fwd2,
    propulsion,
    recovers,
    recoveryBypassed,
  };
};

/**
 * Whether water flows through the shore power converters, from their shared flow sensor: the
 * converters have no flow sensor of their own, so they show together.
 */
export const useShorepowerFlows = () => {
  const flows = [getField(SensorComponentType.Flow, "drives", "drivesFlowShorepower")];

  return { flowing: useFlowing(flows), rate: useFlowRate(flows) };
};

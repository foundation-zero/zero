import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { ValvePortName } from "../../components/actuated-valve";
import { useFlowing, usePumpOn, useValveOpen } from "../../components/flow";
import { getField } from "../../providers";

/** Which stretches of the drives circuit carry water, from its flows, valves and pumps. */
export const useDrivesFlows = () => {
  // Every way round the circuit passes the shore power converters or a prop drive, each with a
  // flow sensor of its own.
  const flowing = useFlowing([
    getField(SensorComponentType.Flow, "drives", "drivesFlowShorepower"),
    getField(SensorComponentType.Flow, "drives", "drivesFlowPropdriveAft1"),
    getField(SensorComponentType.Flow, "drives", "drivesFlowPropdriveAft2"),
    getField(SensorComponentType.Flow, "drives", "drivesFlowPropdriveFwd1"),
    getField(SensorComponentType.Flow, "drives", "drivesFlowPropdriveFwd2"),
  ]);

  const shorepowerSupplyOpen = useValveOpen(
    getField(SensorComponentType.Valve, "drives", "drivesSwitchShorepowerSupply"),
  );
  const shorepowerReturnOpen = useValveOpen(
    getField(SensorComponentType.Valve, "drives", "drivesSwitchShorepowerReturn"),
  );
  const shorepower = computed(() => shorepowerSupplyOpen.value && shorepowerReturnOpen.value);

  // A prop drive takes water through its own switch valve and returns it through its side's flow
  // control valve: 1065-02 for AFT, 1065-03 for FWD.
  const aftReturnOpen = useValveOpen(
    getField(SensorComponentType.Valve, "drives", "drivesFlowcontrolPropdriveAft"),
  );
  const fwdReturnOpen = useValveOpen(
    getField(SensorComponentType.Valve, "drives", "drivesFlowcontrolPropdriveFwd"),
  );
  const aft1Open = useValveOpen(
    getField(SensorComponentType.Valve, "drives", "drivesSwitchPropdriveAft1"),
  );
  const aft2Open = useValveOpen(
    getField(SensorComponentType.Valve, "drives", "drivesSwitchPropdriveAft2"),
  );
  const fwd1Open = useValveOpen(
    getField(SensorComponentType.Valve, "drives", "drivesSwitchPropdriveFwd1"),
  );
  const fwd2Open = useValveOpen(
    getField(SensorComponentType.Valve, "drives", "drivesSwitchPropdriveFwd2"),
  );

  const aft1 = computed(() => aftReturnOpen.value && aft1Open.value);
  const aft2 = computed(() => aftReturnOpen.value && aft2Open.value);
  const fwd1 = computed(() => fwdReturnOpen.value && fwd1Open.value);
  const fwd2 = computed(() => fwdReturnOpen.value && fwd2Open.value);
  const aft = computed(() => aft1.value || aft2.value);
  const fwd = computed(() => fwd1.value || fwd2.value);
  const propulsion = computed(() => aft.value || fwd.value);
  const aftOrShorepower = computed(() => aft.value || shorepower.value);

  // 1046-01 sends the supply past the seawater exchanger (A) or through it to dump heat (B).
  const mixExchanger = getField(SensorComponentType.Valve, "drives", "drivesMixExchanger");
  const heatDumpBypassed = useValveOpen(mixExchanger, ValvePortName.A);
  const dumpsHeat = useValveOpen(mixExchanger, ValvePortName.B);

  // 1046-03 takes the return through the DHW exchanger (A) or past it (B).
  const mixRecovery = getField(SensorComponentType.Valve, "drives", "drivesMixRecovery");
  const recovers = useValveOpen(mixRecovery, ValvePortName.A);
  const recoveryBypassed = useValveOpen(mixRecovery, ValvePortName.B);

  const pump1On = usePumpOn(getField(ControlComponentType.Pump, "drives", "drivesPump1"));
  const pump2On = usePumpOn(getField(ControlComponentType.Pump, "drives", "drivesPump2"));

  return {
    flowing,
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

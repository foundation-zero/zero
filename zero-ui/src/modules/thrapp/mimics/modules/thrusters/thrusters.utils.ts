import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { ValvePortName } from "../../components/actuated-valve";
import { useFlowing, usePumpOn, useValveOpen } from "../../components/flow";
import { getField } from "../../providers";

/** Which stretches of the thrusters circuit carry water, from its flows, valves and pumps. */
export const useThrustersFlows = () => {
  const flowing = useFlowing([
    getField(SensorComponentType.Flow, "thrusters", "thrustersFlowAft"),
    getField(SensorComponentType.Flow, "thrusters", "thrustersFlowFwd"),
  ]);

  const aftOpen = useValveOpen(
    getField(SensorComponentType.Valve, "thrusters", "thrustersFlowcontrolAft"),
  );
  const fwdOpen = useValveOpen(
    getField(SensorComponentType.Valve, "thrusters", "thrustersFlowcontrolFwd"),
  );

  // 1091-01 and 1091-02 send a thruster's return to the PCM on B and recirculate it on A.
  const switchAft = getField(SensorComponentType.Valve, "thrusters", "thrustersSwitchAft");
  const switchFwd = getField(SensorComponentType.Valve, "thrusters", "thrustersSwitchFwd");
  const aftSwitchedToPcm = useValveOpen(switchAft, ValvePortName.B);
  const aftSwitchedToRecirculation = useValveOpen(switchAft, ValvePortName.A);
  const fwdSwitchedToPcm = useValveOpen(switchFwd, ValvePortName.B);
  const fwdSwitchedToRecirculation = useValveOpen(switchFwd, ValvePortName.A);

  const aftToPcm = computed(() => aftOpen.value && aftSwitchedToPcm.value);
  const aftRecirculates = computed(() => aftOpen.value && aftSwitchedToRecirculation.value);
  const fwdToPcm = computed(() => fwdOpen.value && fwdSwitchedToPcm.value);
  const fwdRecirculates = computed(() => fwdOpen.value && fwdSwitchedToRecirculation.value);
  const toPcm = computed(() => aftToPcm.value || fwdToPcm.value);
  const recirculates = computed(() => aftRecirculates.value || fwdRecirculates.value);

  const recoveryOpen = useValveOpen(
    getField(SensorComponentType.Valve, "thrusters", "thrustersSwitchRecovery"),
  );
  const recovers = computed(() => toPcm.value && recoveryOpen.value);

  // 1074 mixes the PCM's return (A) with water taken from the supply to the PCM (B).
  const mixRecovery = getField(SensorComponentType.Valve, "thrusters", "thrustersMixRecovery");
  const pcmReturnOpen = useValveOpen(mixRecovery, ValvePortName.A);
  const inletMixOpen = useValveOpen(mixRecovery, ValvePortName.B);
  const throughPcm = computed(() => toPcm.value && pcmReturnOpen.value);
  const mixes = computed(() => toPcm.value && inletMixOpen.value);

  // 1214-01 sends the supply past the seawater exchanger (A) or through it (B).
  const mixExchanger = getField(SensorComponentType.Valve, "thrusters", "thrustersMixExchanger");
  const bypassOpen = useValveOpen(mixExchanger, ValvePortName.A);
  const exchangerOpen = useValveOpen(mixExchanger, ValvePortName.B);

  const pump1On = usePumpOn(getField(ControlComponentType.Pump, "thrusters", "thrustersPump1"));
  const pump2On = usePumpOn(getField(ControlComponentType.Pump, "thrusters", "thrustersPump2"));

  // The circuit takes the colour of where the thrusters' heat goes: back to them, to the PCM, or
  // to the PCM while some of it is mixed back into the supply.
  const circuitColour = computed(() => {
    if (!toPcm.value) return "stroke-flows-heat-high";
    if (mixes.value) return "stroke-flows-fill-medium";
    return "stroke-flows-use-medium";
  });

  return {
    flowing,
    circuitColour,
    pump1On,
    pump2On,
    aftOpen,
    fwdOpen,
    aftRecirculates,
    fwdRecirculates,
    recirculates,
    aftToPcm,
    fwdToPcm,
    toPcm,
    recovers,
    throughPcm,
    mixes,
    bypassOpen,
    exchangerOpen,
  };
};

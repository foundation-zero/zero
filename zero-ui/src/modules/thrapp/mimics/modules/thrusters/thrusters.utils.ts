import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { ValvePortName } from "../../components/actuated-valve";
import { useFlowing, useFlowRate, usePumpOn, useValveOpen } from "../../components/flow";
import { getField } from "../../providers";

/**
 * Which stretches of the thrusters circuit carry water. A stretch with a flow sensor of its own
 * shows on that sensor, as a valve can be open while no water passes; the others follow the
 * valves and pumps.
 */
export const useThrustersFlows = () => {
  const aftFlow = getField(SensorComponentType.Flow, "thrusters", "thrustersFlowAft");
  const fwdFlow = getField(SensorComponentType.Flow, "thrusters", "thrustersFlowFwd");
  const flowing = useFlowing([aftFlow, fwdFlow]);
  const rate = useFlowRate([aftFlow, fwdFlow]);
  const aftFlowing = useFlowing([aftFlow]);
  const fwdFlowing = useFlowing([fwdFlow]);

  // 1091-01 and 1091-02 send a thruster's return to the PCM on B and recirculate it on A.
  const switchAft = getField(SensorComponentType.Valve, "thrusters", "thrustersSwitchAft");
  const switchFwd = getField(SensorComponentType.Valve, "thrusters", "thrustersSwitchFwd");
  const aftSwitchedToPcm = useValveOpen(switchAft, ValvePortName.B);
  const aftSwitchedToRecirculation = useValveOpen(switchAft, ValvePortName.A);
  const fwdSwitchedToPcm = useValveOpen(switchFwd, ValvePortName.B);
  const fwdSwitchedToRecirculation = useValveOpen(switchFwd, ValvePortName.A);

  const aftToPcm = computed(() => aftFlowing.value && aftSwitchedToPcm.value);
  const aftRecirculates = computed(() => aftFlowing.value && aftSwitchedToRecirculation.value);
  const fwdToPcm = computed(() => fwdFlowing.value && fwdSwitchedToPcm.value);
  const fwdRecirculates = computed(() => fwdFlowing.value && fwdSwitchedToRecirculation.value);
  const toPcm = computed(() => aftToPcm.value || fwdToPcm.value);
  const recirculates = computed(() => aftRecirculates.value || fwdRecirculates.value);

  const recoveryOpen = useValveOpen(
    getField(SensorComponentType.Valve, "thrusters", "thrustersSwitchRecovery"),
  );
  const recovers = computed(() => toPcm.value && recoveryOpen.value);

  // 1218-01 measures the water going through the PCM. 1074 mixes water taken from the supply to
  // the PCM (B) into the PCM's return.
  const recoveryFlowing = useFlowing([
    getField(SensorComponentType.Flow, "thrusters", "thrustersFlowRecovery"),
  ]);
  const throughPcm = computed(() => toPcm.value && recoveryFlowing.value);
  const inletMixOpen = useValveOpen(
    getField(SensorComponentType.Valve, "thrusters", "thrustersMixRecovery"),
    ValvePortName.B,
  );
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
    rate,
    circuitColour,
    pump1On,
    pump2On,
    aftFlowing,
    fwdFlowing,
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

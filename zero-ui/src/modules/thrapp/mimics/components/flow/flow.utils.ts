import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { VALVE_OPEN_THRESHOLD } from "@/modules/thrapp/utils/consts";
import { computed } from "vue";
import { getMimicDataProvider, ModuleField } from "../../providers";
import { ValvePortName } from "../actuated-valve";
import { FlowField } from "./flow.types";

/**
 * The least flow in L/min that counts as water flowing: the least that shows as 0.1 L/min, so
 * a sensor's noise around zero, shown as 0.0 L/min, shows no flow.
 */
export const MIN_FLOW = 0.05;

/** Whether water flows through any of the flow sensors. */
export const useFlowing = (flows: FlowField[]) => {
  const { getSensorValue } = getMimicDataProvider();
  const values = flows.map(getSensorValue);

  return computed(() => values.some((value) => (value.value?.flow.value ?? 0) >= MIN_FLOW));
};

/** The flow through the flow sensors together, in L/min; a sensor without a value adds nothing. */
export const useFlowRate = (flows: FlowField[]) => {
  const { getSensorValue } = getMimicDataProvider();
  const values = flows.map(getSensorValue);

  return computed(() =>
    values.reduce((rate, value) => rate + Math.max(0, value.value?.flow.value ?? 0), 0),
  );
};

/** Drops run at this speed, in mimic units per second, when a circuit's flow rate is unknown. */
export const DEFAULT_DROP_SPEED = 20;

/**
 * How fast the drops in a circuit's flows run, in mimic units per second, for its flow rate in
 * L/min. The speed grows with the square root of the rate, so both a trickle through a PVT string
 * and the thrusters' circuit stay readable.
 */
export const dropSpeed = (rate?: number) => {
  if (rate === undefined) return DEFAULT_DROP_SPEED;
  return Math.min(50, 6 + 4 * Math.sqrt(Math.max(0, rate)));
};

/**
 * Whether a valve lets water through a port. A valve's position is the share through A, so B
 * takes the rest; a two-way valve opens on A. A valve without a position is closed.
 */
export const useValveOpen = (
  valve: ModuleField<SensorComponentType.Valve>,
  port: ValvePortName.A | ValvePortName.B = ValvePortName.A,
) => {
  const { getSensorValue } = getMimicDataProvider();
  const value = getSensorValue(valve);

  return computed(() => {
    const position = value.value?.positionRel.value;
    if (position === undefined) return false;

    const share = port === ValvePortName.A ? position : 1 - position;
    return share >= VALVE_OPEN_THRESHOLD;
  });
};

/** Whether a pump is switched on. */
export const usePumpOn = (pump: ModuleField<ControlComponentType.Pump>) => {
  const { getControlValue } = getMimicDataProvider();
  const value = getControlValue(pump);

  return computed(() => value.value?.on.value ?? false);
};

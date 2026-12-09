import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { VALVE_OPEN_THRESHOLD } from "@/modules/thrapp/utils/consts";
import { computed } from "vue";
import { getMimicDataProvider, ModuleField } from "../../providers";
import { ValvePortName } from "../actuated-valve";
import { FlowField } from "./flow.types";

/** Whether water flows through any of the flow sensors. */
export const useFlowing = (flows: FlowField[]) => {
  const { getSensorValue } = getMimicDataProvider();
  const values = flows.map(getSensorValue);

  return computed(() =>
    values.some((value) => (value.value?.flow.value ?? 0) >= VALVE_OPEN_THRESHOLD),
  );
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

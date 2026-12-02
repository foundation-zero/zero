import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";

/**
 * The thrusters' PCS readings are not in the specs yet (ZERO-2782), so each value reads from its
 * own THRS placeholder field, like the thruster mode in the THRS mimic. Wiring a value means giving
 * it a real source and passing the field it shows to its `SensorValue`.
 */
const modePlaceholder = () => getField(SensorComponentType.Pcs, "thrusters", "placeholder");
const drivePlaceholder = () =>
  getField(SensorComponentType.PropulsionDrive, "propulsionDrive", "placeholder");

const thrusterSources = () => ({
  mode: modePlaceholder(),
  pcsMode: modePlaceholder(),
  pitch: drivePlaceholder(),
  speed: drivePlaceholder(),
  power: drivePlaceholder(),
  torque: drivePlaceholder(),
  oilTemperature: drivePlaceholder(),
});

export const THRUSTERS = [
  { thruster: "thrusterFwd", sources: thrusterSources() },
  { thruster: "thrusterAft", sources: thrusterSources() },
] as const;

import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType, ThrusterMode } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { demoNumber, demoState, withDemo, type DemoValue } from "../../lib/demo.utils";

/**
 * The thrusters' PCS readings are not in the specs yet (ZERO-2782), so each value reads from its
 * own THRS placeholder field, like the thruster mode in the THRS mimic. Wiring a value means giving
 * it a real source and passing the field it shows to its `SensorValue`. The PCS mode has no demo
 * value: its values are unknown yet.
 */
const modePlaceholder = () => getField(SensorComponentType.Pcs, "thrusters", "placeholder");
const drivePlaceholder = () =>
  getField(SensorComponentType.PropulsionDrive, "propulsionDrive", "placeholder");

const THRUSTER_MODES = [
  ThrusterMode.Off,
  ThrusterMode.Propulsion,
  ThrusterMode.Maneuvering,
  ThrusterMode.Regeneration,
];

type ModeSource = ReturnType<typeof modePlaceholder>;

/**
 * A thruster's azimuth runs from -180° to 180°: 0° points aft, positive turns clockwise, negative
 * anticlockwise, and ±180° both point forward. In the demo it is 180° while the thruster
 * regenerates, up to 135° either way while it manoeuvres, and within 15° of 0° otherwise, so
 * only a regenerating thruster points forward.
 */
const demoAzimuth =
  (mode: ModeSource): DemoValue =>
  (demoValueOf) => {
    const manoeuvring = demoNumber(-135, 135)(demoValueOf);
    const steering = demoNumber(-15, 15)(demoValueOf);
    return computed(() => {
      const value = demoValueOf(mode)?.value;
      if (value === ThrusterMode.Regeneration) return 180;
      if (value === ThrusterMode.Maneuvering) return manoeuvring.value;
      return steering.value;
    });
  };

/** In the demo a reading between `min` and `max` while the thruster runs, and 0 while it is off. */
const demoWhileRunning =
  (mode: ModeSource, min: number, max: number): DemoValue =>
  (demoValueOf) => {
    const running = demoNumber(min, max)(demoValueOf);
    return computed(() => (demoValueOf(mode)?.value === ThrusterMode.Off ? 0 : running.value));
  };

const thrusterSources = (maxPower: number) => {
  const mode = withDemo(modePlaceholder(), demoState(THRUSTER_MODES));
  return {
    mode,
    pcsMode: modePlaceholder(),
    azimuth: withDemo(drivePlaceholder(), demoAzimuth(mode)), // °, -180 to 180
    pitch: withDemo(drivePlaceholder(), demoNumber(0, 90)), // °
    speed: withDemo(drivePlaceholder(), demoWhileRunning(mode, 50, 300)), // rpm
    power: withDemo(drivePlaceholder(), demoWhileRunning(mode, 20e3, maxPower)), // W
    torque: withDemo(drivePlaceholder(), demoWhileRunning(mode, 500, 5000)), // Nm
    oilTemperature: withDemo(drivePlaceholder(), demoNumber(10, 60)), // °C
  };
};

/**
 * The bow pod (SPS286, up to 250 kW) and the stern pod (SPS386, up to 400 kW), as in the
 * propulsion control description 9415010.
 */
export const THRUSTERS = [
  { thruster: "thrusterFwd", maxPower: 250e3, sources: thrusterSources(250e3) }, // W
  { thruster: "thrusterAft", maxPower: 400e3, sources: thrusterSources(400e3) }, // W
] as const;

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

/**
 * A thruster's azimuth runs from -180° to 180°: 0° points aft, positive turns clockwise, negative
 * anticlockwise, and ±180° both point forward. In the demo it is 180° while the thruster
 * regenerates, any angle while it manoeuvres, and within 15° of 0° otherwise.
 */
const demoAzimuth =
  (mode: ReturnType<typeof modePlaceholder>): DemoValue =>
  (demoValueOf) => {
    const anywhere = demoNumber(-180, 180)(demoValueOf);
    const steering = demoNumber(-15, 15)(demoValueOf);
    return computed(() => {
      const value = demoValueOf(mode)?.value;
      if (value === ThrusterMode.Regeneration) return 180;
      if (value === ThrusterMode.Maneuvering) return anywhere.value;
      return steering.value;
    });
  };

const thrusterSources = () => {
  const mode = withDemo(modePlaceholder(), demoState(THRUSTER_MODES));
  return {
    mode,
    pcsMode: modePlaceholder(),
    azimuth: withDemo(drivePlaceholder(), demoAzimuth(mode)), // °, -180 to 180
    pitch: withDemo(drivePlaceholder(), demoNumber(0, 90)), // °
    speed: withDemo(drivePlaceholder(), demoNumber(0, 300)), // rpm
    power: withDemo(drivePlaceholder(), demoNumber(0, 250e3)), // W
    torque: withDemo(drivePlaceholder(), demoNumber(0, 5000)), // Nm
    oilTemperature: withDemo(drivePlaceholder(), demoNumber(10, 60)), // °C
  };
};

export const THRUSTERS = [
  { thruster: "thrusterFwd", sources: thrusterSources() },
  { thruster: "thrusterAft", sources: thrusterSources() },
] as const;

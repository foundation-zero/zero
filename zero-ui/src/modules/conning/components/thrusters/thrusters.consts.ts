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
 * In the demo a thruster turns round (180°) while it regenerates, turns anywhere while it
 * manoeuvres and steers a little either side of aft (0°) otherwise.
 */
const demoAzimuth =
  (mode: ReturnType<typeof modePlaceholder>): DemoValue =>
  (demoValueOf) => {
    const anywhere = demoNumber(0, 360)(demoValueOf);
    const steering = demoNumber(-15, 15)(demoValueOf);
    return computed(() => {
      const value = demoValueOf(mode)?.value;
      if (value === ThrusterMode.Regeneration) return 180;
      if (value === ThrusterMode.Maneuvering) return anywhere.value;
      return ((steering.value as number) + 360) % 360;
    });
  };

const thrusterSources = () => {
  const mode = withDemo(modePlaceholder(), demoState(THRUSTER_MODES));
  return {
    mode,
    pcsMode: modePlaceholder(),
    azimuth: withDemo(drivePlaceholder(), demoAzimuth(mode)), // °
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

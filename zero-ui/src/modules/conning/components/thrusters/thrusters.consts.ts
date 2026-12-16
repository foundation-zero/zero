import { ThrsControlPcsMode } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import type { ThrusterDrive } from "../../graphql/queries.types";
import { demoNumber, demoState, withDemo, type DemoValue } from "../../lib/demo.utils";
import { withLive } from "../../lib/live.utils";
import { drivePower } from "../../lib/marpower.utils";

/**
 * Each thruster value reads from its own THRS placeholder field, like the thruster mode in the THRS
 * mimic. The power is live from the thruster's two drives in MarPower, positive while they drive;
 * the PCS readings aren't served yet (ZERO-2860), so they stay placeholders outside the demo. The
 * PCS mode has no demo value: its values are unknown yet.
 */
const modePlaceholder = () => getField(SensorComponentType.Pcs, "thrusters", "placeholder");
const drivePlaceholder = () =>
  getField(SensorComponentType.PropulsionDrive, "propulsionDrive", "placeholder");

const THRUSTER_MODES = [
  ThrsControlPcsMode.Off,
  ThrsControlPcsMode.Propulsion,
  ThrsControlPcsMode.Maneuvering,
  ThrsControlPcsMode.Regeneration,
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
      if (value === ThrsControlPcsMode.Regeneration) return 180;
      if (value === ThrsControlPcsMode.Maneuvering) return manoeuvring.value;
      return steering.value;
    });
  };

/** In the demo a reading between `min` and `max` while the thruster runs, and 0 while it is off. */
const demoWhileRunning =
  (mode: ModeSource, min: number, max: number): DemoValue =>
  (demoValueOf) => {
    const running = demoNumber(min, max)(demoValueOf);
    return computed(() =>
      demoValueOf(mode)?.value === ThrsControlPcsMode.Off ? 0 : running.value,
    );
  };

const thrusterSources = (maxPower: number, drives: ThrusterDrive[]) => {
  const mode = withDemo(modePlaceholder(), demoState(THRUSTER_MODES));
  return {
    mode,
    pcsMode: modePlaceholder(),
    azimuth: withDemo(drivePlaceholder(), demoAzimuth(mode)), // °, -180 to 180
    pitch: withDemo(drivePlaceholder(), demoNumber(0, 90)), // °
    speed: withDemo(drivePlaceholder(), demoWhileRunning(mode, 50, 300)), // rpm
    power: withLive(
      withDemo(drivePlaceholder(), demoWhileRunning(mode, 20e3, maxPower)),
      drivePower(...drives),
    ), // W
    torque: withDemo(drivePlaceholder(), demoWhileRunning(mode, 500, 5000)), // Nm
    oilTemperature: withDemo(drivePlaceholder(), demoNumber(10, 60)), // °C
  };
};

/**
 * The bow pod (SPS286, up to 250 kW) and the stern pod (SPS386, up to 400 kW), as in the
 * propulsion control description 9415010.
 */
export const THRUSTERS = [
  {
    thruster: "thrusterFwd",
    maxPower: 250e3, // W
    sources: thrusterSources(250e3, ["pcsFwdAra1", "pcsFwdAra2"]),
  },
  {
    thruster: "thrusterAft",
    maxPower: 400e3, // W
    sources: thrusterSources(400e3, ["pcsAftAra1", "pcsAftAra2"]),
  },
] as const;

import type { ModuleField } from "@/modules/thrapp/mimics/providers";
import type { SensorComponentType } from "@/modules/thrapp/types/thrs";
import type { LevelBarFlow, LevelBarScale } from "../../level-bar";
import type { ThrusterSources } from "../../thrusters";

/** Where a thruster's dial and its power chip sit, the power it can reach, and its sources. */
export interface ShipThrusterPlace {
  thruster: "thrusterFwd" | "thrusterAft";
  maxPower: number;
  dial: { x: number; y: number };
  chip: { x: number; y: number };
  sources: ThrusterSources;
}

/** The source of a thruster's mode. */
export type ThrusterModeSource = ThrusterSources["mode"];

/** Where one of a thruster's two DC/AC inverters sits, and whether it runs. */
/** Whether an inverter runs: unknown while it isn't read. */
export type ThrusterInverterState = "active" | "idle" | "unknown";

export interface ThrusterInverterPlace {
  inverter: string;
  x: number;
  y: number;
  side: "port" | "starboard";
  active: ModuleField<SensorComponentType>;
}

/**
 * How a thruster's dial looks in a mode: the colour of its pod and of its power fill, and which way
 * a sheen slides over the fill.
 */
export interface ThrusterDialTone {
  pod: string;
  scale: LevelBarScale;
  flow: LevelBarFlow;
}

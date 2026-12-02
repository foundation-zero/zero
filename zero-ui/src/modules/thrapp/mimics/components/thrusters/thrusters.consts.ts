import type { StatusPillTone } from "@/modules/common/components/status-pill";
import { ThrusterMode } from "@/modules/thrapp/types/thrs";

/** A thruster's mode as a status pill, as on the Conning display. */
export const THRUSTER_MODE_TONES: Record<ThrusterMode, StatusPillTone> = {
  [ThrusterMode.Off]: "idle",
  [ThrusterMode.Propulsion]: "attention",
  [ThrusterMode.Maneuvering]: "cooling",
  [ThrusterMode.Regeneration]: "attention",
};

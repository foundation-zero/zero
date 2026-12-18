import type { StatusPillTone } from "@/modules/common/components/status-pill";
import { ThrsControlPcsMode } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";

/** A thruster's mode as a status pill, as on the Conning display. */
export const THRUSTER_MODE_TONES: Record<ThrsControlPcsMode, StatusPillTone> = {
  [ThrsControlPcsMode.Off]: "idle",
  [ThrsControlPcsMode.Sailing]: "idle",
  [ThrsControlPcsMode.Propulsion]: "attention",
  [ThrsControlPcsMode.Maneuvering]: "cooling",
  [ThrsControlPcsMode.Regeneration]: "attention",
};

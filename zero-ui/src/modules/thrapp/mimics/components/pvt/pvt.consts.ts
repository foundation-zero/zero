import type { StatusPillTone } from "@/modules/common/components/status-pill";
import { PvtMode } from "@/modules/thrapp/types/thrs";
import { ModeBadgeMode } from "../mode-badge";

export const PVT_MODE_COLORS: Record<PvtMode, ModeBadgeMode> = {
  [PvtMode.Recovery]: ModeBadgeMode.Active,
  [PvtMode.Warmup]: ModeBadgeMode.BoostingLow,
  [PvtMode.Idle]: ModeBadgeMode.Idle,
};

/** A PVT group's mode as a status pill, as on the Conning display. */
export const PVT_MODE_TONES: Record<PvtMode, StatusPillTone> = {
  [PvtMode.Recovery]: "attention",
  [PvtMode.Warmup]: "heating",
  [PvtMode.Idle]: "idle",
};

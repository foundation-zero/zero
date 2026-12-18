import type { StatusPillTone } from "@/modules/common/components/status-pill";
import { ThrsControlPvtGroupControlModeName } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { ModeBadgeMode } from "../mode-badge";

export const PVT_MODE_COLORS: Record<ThrsControlPvtGroupControlModeName, ModeBadgeMode> = {
  [ThrsControlPvtGroupControlModeName.Recovery]: ModeBadgeMode.Active,
  [ThrsControlPvtGroupControlModeName.Warmup]: ModeBadgeMode.BoostingLow,
  [ThrsControlPvtGroupControlModeName.Idle]: ModeBadgeMode.Idle,
};

/** A PVT group's mode as a status pill, as on the Conning display. */
export const PVT_MODE_TONES: Record<ThrsControlPvtGroupControlModeName, StatusPillTone> = {
  [ThrsControlPvtGroupControlModeName.Recovery]: "attention",
  [ThrsControlPvtGroupControlModeName.Warmup]: "heating",
  [ThrsControlPvtGroupControlModeName.Idle]: "idle",
};

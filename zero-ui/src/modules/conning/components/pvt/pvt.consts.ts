import { getField } from "@/modules/thrapp/mimics/providers";
import { PvtMode, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { demoState, withDemo } from "../../lib/demo.utils";

/**
 * The PVT groups' modes come from the THRS controller (`pvt.controlMode.automaticMode`), which the
 * page doesn't read yet; until it does, each reads from its own placeholder field.
 */
const modePlaceholder = () =>
  withDemo(
    getField(SensorComponentType.Pvt, "pvt", "placeholder"),
    demoState([PvtMode.Idle, PvtMode.Warmup, PvtMode.Recovery]),
  );

export const PVT_GROUPS = [
  { group: "fwd", mode: modePlaceholder() },
  { group: "aft", mode: modePlaceholder() },
  { group: "owners", mode: modePlaceholder() },
] as const;

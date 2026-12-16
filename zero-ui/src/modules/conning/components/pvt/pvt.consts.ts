import { ThrsControlPvtGroupControlModeName } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { PVT_GROUP_NAMES } from "../../graphql/queries";
import type { PvtGroup } from "../../graphql/queries.types";
import { demoState, withDemo } from "../../lib/demo.utils";
import { withLive } from "../../lib/live.utils";
import { pvtGroupMode } from "../../lib/thrs.utils";

/** Each PVT group's mode, live from THRS control's automatic controller. */
const modeSource = (group: PvtGroup) =>
  withLive(
    withDemo(
      getField(SensorComponentType.Pvt, "pvt", "placeholder"),
      demoState([
        ThrsControlPvtGroupControlModeName.Idle,
        ThrsControlPvtGroupControlModeName.Warmup,
        ThrsControlPvtGroupControlModeName.Recovery,
      ]),
    ),
    pvtGroupMode(group),
  );

export const PVT_GROUPS = PVT_GROUP_NAMES.map((group) => ({ group, mode: modeSource(group) }));

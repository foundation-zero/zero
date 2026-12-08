import { MIMICS, MimicKey } from "@/modules/thrapp/router/mimics";
import { PARAMETERS } from "@/modules/thrapp/router/parameters";
import { MainTab } from "./navigation.types";

export const DEFAULT_MODULE: MimicKey = "dhw";

export const DOCUMENTATION_ROUTE = "thrs/documentation";

export const MAIN_TABS: MainTab[] = [
  { name: "thrs/thermal-flows", label: "thermalFlows" },
  { name: "thrs/mimics", label: "mimics", views: MIMICS },
  { name: "thrs/control", label: "controls", views: PARAMETERS },
];

import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { ModuleField } from "../../providers";

export type FlowField = ModuleField<
  SensorComponentType.Flow | SensorComponentType.FlowOnly | SensorComponentType.CalculatedFlow
>;

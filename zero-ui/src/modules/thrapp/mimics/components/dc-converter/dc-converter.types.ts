import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { ModuleField } from "../../providers";

export type DcConverterStatusProps = {
  sources: ModuleField<
    | SensorComponentType.Brightloop
    | SensorComponentType.Ugrid
    | SensorComponentType.ShorePowerConverter
  >[];
};

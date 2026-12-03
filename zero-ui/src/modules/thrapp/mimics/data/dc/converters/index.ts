import { TooltipContent } from "@/modules/thrapp/components/tooltip";
import { ModuleField } from "@/modules/thrapp/mimics/providers";
import { MimicKey } from "@/modules/thrapp/router/mimics";
import { DcConverterGroup } from "@/modules/thrapp/state";
import { MimicComponentType } from "@/modules/thrapp/types";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { toFieldsMap, toInstance } from "../../../modules";
import { fieldTooltip } from "../../../modules/shared";
import { getField } from "../../../providers";

// What each kind of converter does, as its modal is titled; its tile names its brand.
const COMPONENT_TYPES = {
  [SensorComponentType.BrightloopGroup]: "DC/DC converters",
  [SensorComponentType.UgridGroup]: "DC/AC inverters",
  [SensorComponentType.Brightloop]: "DC/DC converter",
  [SensorComponentType.Ugrid]: "DC/AC inverter",
} as const;

const dcConverter = (
  source: ModuleField<SensorComponentType.UgridGroup | SensorComponentType.BrightloopGroup, "dc">,
  converters: ModuleField<SensorComponentType.Ugrid | SensorComponentType.Brightloop>[],
  heatTransfer: ModuleField<SensorComponentType.HeatTransferDevice, "dc">,
  group: DcConverterGroup,
  mimic: MimicKey,
  tooltip: TooltipContent,
) =>
  toInstance<MimicComponentType.DcConverter>({
    controls: {},
    controllerState: {},
    custom: { converters, group, mimic },
    parameters: {},
    sensors: {
      heatTransfer: heatTransfer,
    },
    // TODO: design how a group tile shows its total (summed power, max temperature)
    source,
    get tooltip(): TooltipContent {
      return {
        componentType: COMPONENT_TYPES[source[0]],
        ...tooltip,
      };
    },
  });

const powerConverter = (
  source: ModuleField<SensorComponentType.Brightloop | SensorComponentType.Ugrid>,
  heatTransfer: ModuleField<SensorComponentType.HeatTransferDevice, "dc">,
  tooltip: Partial<TooltipContent>,
  converters?: ModuleField<SensorComponentType.BrightloopConverter, "batteryPack">[],
) =>
  toInstance<MimicComponentType.PowerConverter>({
    controls: {},
    controllerState: {},
    custom: { converters },
    parameters: {},
    sensors: {
      heatTransfer,
    },
    source,
    get tooltip() {
      return fieldTooltip(this.source, {
        componentType: COMPONENT_TYPES[source[0]],
        ...tooltip,
      });
    },
  });

export const DC_CONVERTER_DATA = toFieldsMap({
  [MimicComponentType.DcConverter]: {
    aft: dcConverter(
      getField(SensorComponentType.BrightloopGroup, "dc", "dcAftBrightloops"),
      [
        getField(SensorComponentType.Brightloop, "dc", "dcBrightloopAft1"),
        getField(SensorComponentType.Brightloop, "dc", "dcBrightloopAft2"),
        getField(SensorComponentType.Brightloop, "dc", "dcBrightloopAft3"),
        getField(SensorComponentType.Brightloop, "dc", "dcBrightloopAft4"),
      ],
      getField(SensorComponentType.HeatTransferDevice, "dc", "dcAftHeat"),
      "brightloopsAft",
      "dc-aft",
      {
        title: "Brightloops AFT",
        technicalName: "dc-brightloop-aft",
        mqttTopic: "dc-brightloop-aft",
      },
    ),
    ugrid: dcConverter(
      getField(SensorComponentType.UgridGroup, "dc", "dcUgrids"),
      [
        getField(SensorComponentType.Ugrid, "dcAcInverter", "_05_11U101"),
        getField(SensorComponentType.Ugrid, "dcAcInverter", "_05_12U101"),
      ],
      getField(SensorComponentType.HeatTransferDevice, "dc", "dcUgridHeat"),
      "ugrids",
      "dc-ugrid",
      { title: "µGrids", technicalName: "dc-ugrids", mqttTopic: "dc-ugrids" },
    ),
    fwd: dcConverter(
      getField(SensorComponentType.BrightloopGroup, "dc", "dcFwdBrightloops"),
      [
        getField(SensorComponentType.Brightloop, "dc", "dcBrightloopFwd1"),
        getField(SensorComponentType.Brightloop, "dc", "dcBrightloopFwd2"),
      ],
      getField(SensorComponentType.HeatTransferDevice, "dc", "dcFwdHeat"),
      "brightloopsFwd",
      "dc-fwd",
      {
        title: "Brightloops FWD",
        technicalName: "dc-brightloop-fwd",
        mqttTopic: "dc-brightloop-fwd",
      },
    ),
  },
  [MimicComponentType.PowerConverter]: {
    "aft-1": powerConverter(
      getField(SensorComponentType.Brightloop, "dc", "dcBrightloopAft1"),
      getField(SensorComponentType.HeatTransferDevice, "dc", "dcBrightloopAft1Heat"),
      { title: "Brightloop AFT 1" },
      [
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_44_1"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_44_2"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_44_3"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_44_4"),
      ],
    ),
    "aft-2": powerConverter(
      getField(SensorComponentType.Brightloop, "dc", "dcBrightloopAft2"),
      getField(SensorComponentType.HeatTransferDevice, "dc", "dcBrightloopAft2Heat"),
      { title: "Brightloop AFT 2" },
      [
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_43_1"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_43_2"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_43_3"),
      ],
    ),
    "aft-3": powerConverter(
      getField(SensorComponentType.Brightloop, "dc", "dcBrightloopAft3"),
      getField(SensorComponentType.HeatTransferDevice, "dc", "dcBrightloopAft3Heat"),
      { title: "Brightloop AFT 3" },
      [
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_42_1"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_42_2"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_42_3"),
      ],
    ),
    "aft-4": powerConverter(
      getField(SensorComponentType.Brightloop, "dc", "dcBrightloopAft4"),
      getField(SensorComponentType.HeatTransferDevice, "dc", "dcBrightloopAft4Heat"),
      { title: "Brightloop AFT 4" },
      [
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_41_1"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_41_2"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_41_3"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_41_4"),
      ],
    ),
    "ugrid-1": powerConverter(
      getField(SensorComponentType.Ugrid, "dcAcInverter", "_05_11U101"),
      getField(SensorComponentType.HeatTransferDevice, "dc", "dcUgrid1Heat"),
      { title: "µGrid AFT", technicalName: "05-11-u101", mqttTopic: ".../05-11-u101" },
    ),
    "ugrid-2": powerConverter(
      getField(SensorComponentType.Ugrid, "dcAcInverter", "_05_12U101"),
      getField(SensorComponentType.HeatTransferDevice, "dc", "dcUgrid2Heat"),
      { title: "µGrid FWD", technicalName: "05-12-u101", mqttTopic: ".../05-12-u101" },
    ),
    "fwd-1": powerConverter(
      getField(SensorComponentType.Brightloop, "dc", "dcBrightloopFwd1"),
      getField(SensorComponentType.HeatTransferDevice, "dc", "dcBrightloopFwd1Heat"),
      { title: "Brightloop FWD 1" },
      [
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_46_1"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_46_2"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_46_3"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_46_4"),
      ],
    ),
    "fwd-2": powerConverter(
      getField(SensorComponentType.Brightloop, "dc", "dcBrightloopFwd2"),
      getField(SensorComponentType.HeatTransferDevice, "dc", "dcBrightloopFwd2Heat"),
      { title: "Brightloop FWD 2" },
      [
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_45_1"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_45_2"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_45_3"),
        getField(SensorComponentType.BrightloopConverter, "batteryPack", "_05_45_4"),
      ],
    ),
  },
});

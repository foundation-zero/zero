import { MimicComponentType } from "@/modules/thrapp/types";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { toFieldsMap, toInstance } from "../../../modules";
import { fieldTooltip } from "../../../modules/shared";
import { getField } from "../../../providers";

const propdrive = (
  field: "pcsAftAra1" | "pcsAftAra2" | "pcsFwdAra1" | "pcsFwdAra2",
  heatField:
    | "drivesPropdriveAft1Heat"
    | "drivesPropdriveAft2Heat"
    | "drivesPropdriveFwd1Heat"
    | "drivesPropdriveFwd2Heat",
  pcs: "pcsAft" | "pcsFwd",
  title: string,
) =>
  toInstance<MimicComponentType.PropulsionDrive>({
    controls: {},
    controllerState: {},
    custom: {},
    parameters: {},
    sensors: {
      heatTransfer: getField(SensorComponentType.HeatTransferDevice, "drives", heatField),
      pcs: getField(SensorComponentType.Pcs, "propulsionPcs", pcs),
    },
    source: getField(SensorComponentType.PropulsionDrive, "propulsionDrive", field),
    get tooltip() {
      return fieldTooltip(this.source, { title });
    },
  });

const shorePowerConverter = (
  field: "_07_11Tbc1A" | "_07_11Tbc1B" | "_07_12Tbc1A" | "_07_12Tbc1B",
  title: string,
) =>
  toInstance<MimicComponentType.PowerConverter>({
    controls: {},
    controllerState: {},
    custom: {},
    parameters: {},
    // The converters only report their power and temperatures; heat is measured per group.
    sensors: {},
    source: getField(SensorComponentType.ShorePowerConverter, "dc700VShoreConverter", field),
    get tooltip() {
      return fieldTooltip(this.source, { title, componentType: "Shore power converter" });
    },
  });

export const DRIVES_ASSET_DATA = toFieldsMap({
  [MimicComponentType.PropulsionCooler]: {
    "1012": toInstance<MimicComponentType.PropulsionCooler>({
      controls: {},
      controllerState: {},
      custom: {},
      parameters: {},
      sensors: {},
      source: getField(SensorComponentType.HeatTransferDevice, "drives", "drivesAftOilCoolerHeat"),
      get tooltip() {
        return fieldTooltip(this.source, {
          title: "aft",
        });
      },
    }),
    "1013": toInstance<MimicComponentType.PropulsionCooler>({
      controls: {},
      controllerState: {},
      custom: {},
      parameters: {},
      sensors: {},
      source: getField(SensorComponentType.HeatTransferDevice, "drives", "drivesFwdOilCoolerHeat"),
      get tooltip() {
        return fieldTooltip(this.source, {
          title: "fwd",
        });
      },
    }),
  },
  [MimicComponentType.PropulsionDrive]: {
    propdriveAft1: propdrive("pcsAftAra1", "drivesPropdriveAft1Heat", "pcsAft", "Aradex AFT 1"),
    propdriveAft2: propdrive("pcsAftAra2", "drivesPropdriveAft2Heat", "pcsAft", "Aradex AFT 2"),
    propdriveFwd1: propdrive("pcsFwdAra1", "drivesPropdriveFwd1Heat", "pcsFwd", "Aradex FWD 1"),
    propdriveFwd2: propdrive("pcsFwdAra2", "drivesPropdriveFwd2Heat", "pcsFwd", "Aradex FWD 2"),
  },
  [MimicComponentType.ShorePowerConverter]: {
    shorepower: toInstance<MimicComponentType.ShorePowerConverter>({
      controls: {},
      controllerState: {},
      custom: {
        mimic: "drives-shorepower",
        converters: [
          getField(SensorComponentType.ShorePowerConverter, "dc700VShoreConverter", "_07_11Tbc1A"),
          getField(SensorComponentType.ShorePowerConverter, "dc700VShoreConverter", "_07_11Tbc1B"),
          getField(SensorComponentType.ShorePowerConverter, "dc700VShoreConverter", "_07_12Tbc1A"),
          getField(SensorComponentType.ShorePowerConverter, "dc700VShoreConverter", "_07_12Tbc1B"),
        ],
      },
      parameters: {},
      sensors: {
        heatTransfer: getField(
          SensorComponentType.HeatTransferDevice,
          "drives",
          "drivesShorepowerHeat",
        ),
      },
      // TODO: design how a group tile shows its total (summed power, max temperature)
      source: getField(SensorComponentType.ShorePowerGroup, "drives", "drivesShorepower"),
      get tooltip() {
        return fieldTooltip(this.source, {
          title: "ESIs",
          componentType: "Shore power converters",
        });
      },
    }),
  },
  [MimicComponentType.PowerConverter]: {
    "shorepower-1a": shorePowerConverter("_07_11Tbc1A", "ESI 1A"),
    "shorepower-1b": shorePowerConverter("_07_11Tbc1B", "ESI 1B"),
    "shorepower-2a": shorePowerConverter("_07_12Tbc1A", "ESI 2A"),
    "shorepower-2b": shorePowerConverter("_07_12Tbc1B", "ESI 2B"),
  },
});

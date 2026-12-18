import { tScoped } from "@/modules/common/lib/utils";
import { isControlledModule, ThrsModules } from "@/modules/thrapp/lib/consts";
import {
  MarpowerEnumAmcsMode,
  ThrsControlAdsorptionControlModeName,
  ThrsControlConvertersControlModeName,
  ThrsControlDhwBoostingModeName,
  ThrsControlDhwFillingModeName,
  ThrsControlPcmControlModeName,
  ThrsControlPropulsionDrivesControlModeName,
  ThrsControlPvtGroupControlModeName,
  ThrsControlShorepowerControlModeName,
  ThrsControlThrustersControlModeName,
} from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { DcConverterGroup, DrivesTarget, PvtGroup } from "@/modules/thrapp/state/state.types";
import {
  AdsorptionAutomaticMode,
  ControlStatus,
  DcAutomaticMode,
  DhwAutomaticMode,
  DrivesAutomaticMode,
  PcmAutomaticMode,
  PvtAutomaticMode,
  ThrustersAutomaticMode,
  useAutomationStore,
} from "@/modules/thrapp/stores/automation";
import { computed, MaybeRef, unref } from "vue";
import { NamedValue } from "vue-i18n";
import { ModeBadgeMode } from "./mode-badge.consts";
import { ModeTarget, ModuleModeBadge } from "./mode-badge.types";

/** Translates a key relative to `thrapp.mimics.modeBadge`. */
type Translate = (key: string, values?: NamedValue) => string;

// Modules that control several targets get one badge per target, labelled with its prefix.
const PVT_TARGETS: PvtGroup[] = ["fwd", "aft", "owners"];
const DC_TARGETS: DcConverterGroup[] = ["brightloopsAft", "brightloopsFwd", "ugrids"];
const DRIVES_TARGETS: DrivesTarget[] = ["shorepower", "drives"];
const MODULE_TARGETS: Partial<Record<keyof ThrsModules, ModeTarget[]>> = {
  pvt: PVT_TARGETS,
  dc: DC_TARGETS,
  drives: DRIVES_TARGETS,
};

const PVT_MODES: Record<ThrsControlPvtGroupControlModeName, ModeBadgeMode> = {
  [ThrsControlPvtGroupControlModeName.Idle]: ModeBadgeMode.Idle,
  [ThrsControlPvtGroupControlModeName.Warmup]: ModeBadgeMode.BoostingLow,
  [ThrsControlPvtGroupControlModeName.Recovery]: ModeBadgeMode.Using,
};

const DC_MODES: Record<ThrsControlConvertersControlModeName, ModeBadgeMode> = {
  [ThrsControlConvertersControlModeName.Idle]: ModeBadgeMode.Idle,
  [ThrsControlConvertersControlModeName.Recovery]: ModeBadgeMode.Using,
};

const SHOREPOWER_MODES: Record<ThrsControlShorepowerControlModeName, ModeBadgeMode> = {
  [ThrsControlShorepowerControlModeName.Idle]: ModeBadgeMode.Idle,
  [ThrsControlShorepowerControlModeName.Recovery]: ModeBadgeMode.Using,
};

const PROPULSION_DRIVES_MODES: Record<ThrsControlPropulsionDrivesControlModeName, ModeBadgeMode> = {
  [ThrsControlPropulsionDrivesControlModeName.Idle]: ModeBadgeMode.Idle,
  [ThrsControlPropulsionDrivesControlModeName.Standby]: ModeBadgeMode.Active,
  [ThrsControlPropulsionDrivesControlModeName.Recovery]: ModeBadgeMode.Using,
  [ThrsControlPropulsionDrivesControlModeName.Cooldown]: ModeBadgeMode.CoolingLow,
};

const drivesModeBadge = (drivesMode: DrivesAutomaticMode, target: DrivesTarget): ModeBadgeMode =>
  target === "shorepower"
    ? SHOREPOWER_MODES[drivesMode.shorepower.mode]
    : PROPULSION_DRIVES_MODES[drivesMode.drives.mode];

// Every adsorption mode gets the same badge; only its label tells them apart.
const ADSORPTION_MODES: Record<ThrsControlAdsorptionControlModeName, ModeBadgeMode> = {
  [ThrsControlAdsorptionControlModeName.Idle]: ModeBadgeMode.Active,
  [ThrsControlAdsorptionControlModeName.Cooling]: ModeBadgeMode.Active,
  [ThrsControlAdsorptionControlModeName.FreeCooling]: ModeBadgeMode.Active,
};

const PCM_MODES: Record<ThrsControlPcmControlModeName, ModeBadgeMode> = {
  [ThrsControlPcmControlModeName.Idle]: ModeBadgeMode.Idle,
  [ThrsControlPcmControlModeName.Supplying]: ModeBadgeMode.Using,
  [ThrsControlPcmControlModeName.Boosting]: ModeBadgeMode.BoostingLow,
  [ThrsControlPcmControlModeName.Charging]: ModeBadgeMode.Boosting,
};

const DHW_BOOSTING_MODES: Record<ThrsControlDhwBoostingModeName, ModeBadgeMode> = {
  [ThrsControlDhwBoostingModeName.Idle]: ModeBadgeMode.Idle,
  [ThrsControlDhwBoostingModeName.BoostingLowTemperature]: ModeBadgeMode.BoostingLow,
  [ThrsControlDhwBoostingModeName.BoostingHighTemperature]: ModeBadgeMode.Boosting,
  [ThrsControlDhwBoostingModeName.BoostingHeatpump]: ModeBadgeMode.BoostingHigh,
};

const DHW_FILLING_MODES: Record<ThrsControlDhwFillingModeName, ModeBadgeMode> = {
  [ThrsControlDhwFillingModeName.Idle]: ModeBadgeMode.Idle,
  [ThrsControlDhwFillingModeName.Filling]: ModeBadgeMode.Filling,
};

const THRUSTERS_MODES: Record<ThrsControlThrustersControlModeName, ModeBadgeMode> = {
  [ThrsControlThrustersControlModeName.Idle]: ModeBadgeMode.Idle,
  [ThrsControlThrustersControlModeName.Warmup]: ModeBadgeMode.BoostingLow,
  [ThrsControlThrustersControlModeName.Recovery]: ModeBadgeMode.Using,
  [ThrsControlThrustersControlModeName.Cooling]: ModeBadgeMode.Cooling,
  [ThrsControlThrustersControlModeName.Cooldown]: ModeBadgeMode.CoolingLow,
};

const AMCS_MODES = [
  MarpowerEnumAmcsMode.Local,
  MarpowerEnumAmcsMode.Manual,
  MarpowerEnumAmcsMode.Auto,
];

/**
 * The mode badges of a module: one per target of its automatic mode, or the reason it is not
 * under control (AMCS mode, or one "Manual control" badge per target). A module without a
 * controller has no modes.
 */
export function getModuleModes(
  module: keyof ThrsModules,
  control: ControlStatus | undefined,
  t: Translate,
  targets?: ModeTarget[],
): ModuleModeBadge[] {
  if (!isControlledModule(module)) {
    return [];
  }

  const status = control?.modules?.[module as keyof ControlStatus["modules"]];
  const automaticMode = status?.controlMode?.automaticMode;
  const amcsMode = status?.sensorValues?.mode?.mode.value;

  // Only the requested targets of a multi-target module, e.g. the PVT groups of one sub-mimic.
  const isShown = (target: ModeTarget) => !targets || targets.includes(target);
  const shownTargets = (MODULE_TARGETS[module] ?? []).filter(isShown);
  // A prefix tells targets apart, so a single target is shown without it.
  const prefixed = (target: ModeTarget, label: string) =>
    shownTargets.length > 1
      ? t("prefixed", { prefix: t(`prefixes.${module}.${target}`), label })
      : label;

  if (amcsMode !== MarpowerEnumAmcsMode.External) {
    const label = amcsMode && AMCS_MODES.includes(amcsMode) ? t(`amcs.${amcsMode}`) : undefined;
    return [{ mode: ModeBadgeMode.AdvisoryOff, label }];
  }

  // Unknown until the control mode is loaded; never announce manual control before that.
  if (!status?.controlMode) {
    return [];
  }

  if (!status.controlMode.automatic) {
    const label = t(`modes.${ModeBadgeMode.ManualControl}`);
    return MODULE_TARGETS[module]
      ? shownTargets.map((target) => ({
          mode: ModeBadgeMode.ManualControl,
          label: prefixed(target, label),
        }))
      : [{ mode: ModeBadgeMode.ManualControl, label }];
  }

  if (!automaticMode) {
    return [];
  }

  switch (module) {
    case "pvt": {
      const pvtMode = automaticMode as PvtAutomaticMode;
      return PVT_TARGETS.filter(isShown).map((target) => {
        const { mode } = pvtMode[target];
        return { mode: PVT_MODES[mode], label: prefixed(target, t(`modes.pvt.${mode}`)) };
      });
    }
    case "dc": {
      const dcMode = automaticMode as DcAutomaticMode;
      return DC_TARGETS.filter(isShown).map((target) => {
        const { mode } = dcMode[target];
        return { mode: DC_MODES[mode], label: prefixed(target, t(`modes.dc.${mode}`)) };
      });
    }
    case "drives": {
      const drivesMode = automaticMode as DrivesAutomaticMode;
      return DRIVES_TARGETS.filter(isShown).map((target) => {
        const { mode } = drivesMode[target];
        return {
          mode: drivesModeBadge(drivesMode, target),
          label: prefixed(target, t(`modes.drives.${mode}`)),
        };
      });
    }
    case "adsorption": {
      const { mode } = automaticMode as AdsorptionAutomaticMode;
      return [{ mode: ADSORPTION_MODES[mode], label: t(`modes.adsorption.${mode}`) }];
    }
    case "pcm": {
      const { mode } = automaticMode as PcmAutomaticMode;
      return [{ mode: PCM_MODES[mode], label: t(`modes.pcm.${mode}`) }];
    }
    case "dhw": {
      const { boostingMode, fillingMode } = automaticMode as DhwAutomaticMode;
      return [
        {
          mode: DHW_BOOSTING_MODES[boostingMode],
          label: t(`modes.dhw.boosting.${boostingMode}`),
        },
        {
          mode: DHW_FILLING_MODES[fillingMode],
          label: t(`modes.dhw.filling.${fillingMode}`),
        },
      ];
    }
    case "thrusters": {
      const { mode } = automaticMode as ThrustersAutomaticMode;
      return [{ mode: THRUSTERS_MODES[mode], label: t(`modes.thrusters.${mode}`) }];
    }
    default:
      return [
        { mode: ModeBadgeMode.Active, label: t(`modes.${module}`, automaticMode as NamedValue) },
      ];
  }
}

export const useModuleMode = (
  moduleRef?: MaybeRef<keyof ThrsModules | undefined>,
  targetsRef?: MaybeRef<ModeTarget[] | undefined>,
) => {
  const t = tScoped("thrapp.mimics.modeBadge");
  const automation = useAutomationStore();

  return computed(() => {
    const module = unref(moduleRef);
    return module ? getModuleModes(module, automation.control, t, unref(targetsRef)) : [];
  });
};

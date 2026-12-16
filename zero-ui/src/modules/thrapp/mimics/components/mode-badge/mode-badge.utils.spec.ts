import i18n from "@/i18n";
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
import { ControlStatus } from "@/modules/thrapp/stores/automation";
import { describe, expect, it } from "vitest";
import { NamedValue } from "vue-i18n";
import { ModeBadgeMode } from "./mode-badge.consts";
import { getModuleModes } from "./mode-badge.utils";

const t = (key: string, values?: NamedValue) =>
  i18n.global.t(`thrapp.mimics.modeBadge.${key}`, values ?? {});

const amcs = (value: MarpowerEnumAmcsMode) => ({ mode: { mode: { value } } });

const withModule = (module: string, status: object) =>
  ({ modules: { [module]: status } }) as unknown as ControlStatus;

const automatic = (module: string, automaticMode: object | null) =>
  withModule(module, {
    controlMode: { automatic: !!automaticMode, automaticMode },
    sensorValues: amcs(MarpowerEnumAmcsMode.External),
  });

const labels = (module: Parameters<typeof getModuleModes>[0], control?: ControlStatus) =>
  getModuleModes(module, control, t).map(({ label }) => label);

describe("getModuleModes", () => {
  it("prefixes each PVT target, front to back and then the owners", () => {
    const control = automatic("pvt", {
      fwd: { mode: ThrsControlPvtGroupControlModeName.Recovery },
      aft: { mode: ThrsControlPvtGroupControlModeName.Recovery },
      owners: { mode: ThrsControlPvtGroupControlModeName.Idle },
    });

    expect(getModuleModes("pvt", control, t)).toEqual([
      { mode: ModeBadgeMode.Using, label: "FWD - Recovery" },
      { mode: ModeBadgeMode.Using, label: "AFT - Recovery" },
      { mode: ModeBadgeMode.Idle, label: "Owners - Idle" },
    ]);
  });

  it("only shows the requested targets, prefixed while there are several", () => {
    const control = automatic("pvt", {
      fwd: { mode: ThrsControlPvtGroupControlModeName.Recovery },
      aft: { mode: ThrsControlPvtGroupControlModeName.Warmup },
      owners: { mode: ThrsControlPvtGroupControlModeName.Idle },
    });

    expect(getModuleModes("pvt", control, t, ["fwd", "aft"])).toEqual([
      { mode: ModeBadgeMode.Using, label: "FWD - Recovery" },
      { mode: ModeBadgeMode.BoostingLow, label: "AFT - Warmup" },
    ]);
    expect(getModuleModes("pvt", control, t, ["owners"])).toEqual([
      { mode: ModeBadgeMode.Idle, label: "Idle" },
    ]);
  });

  it("shows one unprefixed manual control badge for a single requested target", () => {
    expect(getModuleModes("pvt", automatic("pvt", null), t, ["owners"])).toEqual([
      { mode: ModeBadgeMode.ManualControl, label: "Manual control" },
    ]);
  });

  it("prefixes each DC converter group", () => {
    const control = automatic("dc", {
      brightloopsAft: { mode: ThrsControlConvertersControlModeName.Idle },
      brightloopsFwd: { mode: ThrsControlConvertersControlModeName.Recovery },
      ugrids: { mode: ThrsControlConvertersControlModeName.Idle },
    });

    expect(labels("dc", control)).toEqual(["AFT - Idle", "FWD - Recovery", "µGrids - Idle"]);
  });

  it("prefixes the shore power and the propulsion drives", () => {
    const control = automatic("drives", {
      shorepower: { mode: ThrsControlShorepowerControlModeName.Recovery },
      drives: { mode: ThrsControlPropulsionDrivesControlModeName.Cooldown },
    });

    expect(getModuleModes("drives", control, t)).toEqual([
      { mode: ModeBadgeMode.Using, label: "Shore power - Recovery" },
      { mode: ModeBadgeMode.CoolingLow, label: "Propulsion drives - Cooldown" },
    ]);
    expect(getModuleModes("drives", control, t, ["shorepower"])).toEqual([
      { mode: ModeBadgeMode.Using, label: "Recovery" },
    ]);
  });

  it("shows standby propulsion drives as active", () => {
    const control = automatic("drives", {
      shorepower: { mode: ThrsControlShorepowerControlModeName.Idle },
      drives: { mode: ThrsControlPropulsionDrivesControlModeName.Standby },
    });

    expect(getModuleModes("drives", control, t)).toEqual([
      { mode: ModeBadgeMode.Idle, label: "Shore power - Idle" },
      { mode: ModeBadgeMode.Active, label: "Propulsion drives - Standby" },
    ]);
  });

  it("shows the modes of a single-target module without a prefix", () => {
    const control = automatic("dhw", {
      boostingMode: ThrsControlDhwBoostingModeName.BoostingHighTemperature,
      fillingMode: ThrsControlDhwFillingModeName.Filling,
    });

    expect(getModuleModes("dhw", control, t)).toEqual([
      { mode: ModeBadgeMode.Boosting, label: "Boosting HT" },
      { mode: ModeBadgeMode.Filling, label: "Filling" },
    ]);
  });

  it.each([
    [
      "thrusters",
      ThrsControlThrustersControlModeName.Cooldown,
      ModeBadgeMode.CoolingLow,
      "Cooldown",
    ],
    [
      "adsorption",
      ThrsControlAdsorptionControlModeName.FreeCooling,
      ModeBadgeMode.Active,
      "Free cooling",
    ],
    ["pcm", ThrsControlPcmControlModeName.Charging, ModeBadgeMode.Boosting, "Charging"],
  ] as const)("shows the %s' mode %s", (module, automaticMode, mode, label) => {
    expect(getModuleModes(module, automatic(module, { mode: automaticMode }), t)).toEqual([
      { mode, label },
    ]);
  });

  it("shows one manual control badge per target under manual control", () => {
    expect(getModuleModes("pvt", automatic("pvt", null), t)).toEqual([
      { mode: ModeBadgeMode.ManualControl, label: "FWD - Manual control" },
      { mode: ModeBadgeMode.ManualControl, label: "AFT - Manual control" },
      { mode: ModeBadgeMode.ManualControl, label: "Owners - Manual control" },
    ]);
    expect(labels("thrusters", automatic("thrusters", null))).toEqual(["Manual control"]);
  });

  it("shows no badges while the control mode is unknown", () => {
    const control = withModule("pvt", {
      controlMode: null,
      sensorValues: amcs(MarpowerEnumAmcsMode.External),
    });

    expect(getModuleModes("pvt", control, t)).toEqual([]);
  });

  it("follows the automatic flag rather than the presence of an automatic mode", () => {
    const automaticWithoutMode = withModule("pvt", {
      controlMode: { automatic: true, automaticMode: null },
      sensorValues: amcs(MarpowerEnumAmcsMode.External),
    });
    const manualWithStaleMode = withModule("thrusters", {
      controlMode: {
        automatic: false,
        automaticMode: { mode: ThrsControlThrustersControlModeName.Cooling },
      },
      sensorValues: amcs(MarpowerEnumAmcsMode.External),
    });

    expect(getModuleModes("pvt", automaticWithoutMode, t)).toEqual([]);
    expect(labels("thrusters", manualWithStaleMode)).toEqual(["Manual control"]);
  });

  it("names the AMCS mode when the advisory mode is disabled", () => {
    const control = withModule("pvt", { sensorValues: amcs(MarpowerEnumAmcsMode.Manual) });

    expect(getModuleModes("pvt", control, t)).toEqual([
      { mode: ModeBadgeMode.AdvisoryOff, label: "AMCS manual" },
    ]);
  });

  it("falls back to the generic advisory off badge while the status is unknown", () => {
    expect(getModuleModes("pvt", undefined, t)).toEqual([
      { mode: ModeBadgeMode.AdvisoryOff, label: undefined },
    ]);
  });
});

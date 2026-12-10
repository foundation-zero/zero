import { ENV } from "./settings";

export const enum ZeroApps {
  thrsim = "thrsim",
  thrs = "thrs",
  loads = "loads",
  grafana = "grafana",
  domestic = "domestic",
  sailSystem = "sailSystem",
  powerTags = "powerTags",
  alarms = "alarms",
  conning = "conning",
  fiberOptics = "fiberOptics",
}

const DEFAULT_INCLUDED_APPS: ZeroApps[] = [
  ZeroApps.loads,
  ZeroApps.fiberOptics,
  ZeroApps.thrs,
  ZeroApps.domestic,
];

const VALID_APPS = new Set<ZeroApps>([
  ZeroApps.thrsim,
  ZeroApps.thrs,
  ZeroApps.loads,
  ZeroApps.grafana,
  ZeroApps.domestic,
  ZeroApps.sailSystem,
  ZeroApps.powerTags,
  ZeroApps.alarms,
  ZeroApps.conning,
  ZeroApps.fiberOptics,
]);

const envIncludedApps = String(ENV.VITE_INCLUDE_APPS)
  .split(",")
  .map((s) => s.trim())
  .filter((s): s is ZeroApps => VALID_APPS.has(s as ZeroApps));

export const INCLUDED_APPS: ZeroApps[] = envIncludedApps.length
  ? [...new Set(envIncludedApps)]
  : DEFAULT_INCLUDED_APPS;

import type { BATTERY_CHARGING_BADGES } from "./energy.consts";

export type BatteryChargingState = keyof typeof BATTERY_CHARGING_BADGES;

import { ZiDcConverter, ZiPlug3 } from "@/modules/common/components/icons";
import { SensorComponentType, SensorDefinitionMap } from "@/modules/thrapp/types/thrs";
import { Component } from "vue";
import { PowerConverterSourceType } from "./power-converter.types";

export const POWER_CONVERTER_WIDTH = 200;
export const POWER_CONVERTER_HEIGHT = 196;

export const POWER_CONVERTER_ICONS: Record<PowerConverterSourceType, Component> = {
  [SensorComponentType.Brightloop]: ZiDcConverter,
  [SensorComponentType.Ugrid]: ZiDcConverter,
  [SensorComponentType.ShorePowerConverter]: ZiPlug3,
};

/** The field of a converter's internal temperature, shown on its tile and in its modal. */
export const POWER_CONVERTER_TEMPERATURE_FIELDS: {
  [Type in PowerConverterSourceType]: keyof SensorDefinitionMap[Type];
} = {
  [SensorComponentType.Brightloop]: "maxChannelTemperature",
  [SensorComponentType.Ugrid]: "tempPowerStage",
  [SensorComponentType.ShorePowerConverter]: "esiIgbtMaxTemperature",
};

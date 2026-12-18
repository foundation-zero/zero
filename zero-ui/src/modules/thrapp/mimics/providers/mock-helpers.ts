import { stamp, stampWithSource } from "@/modules/common/lib/utils";
import { PID, Stamped } from "@/modules/common/types";
import {
  MarpowerEnumAmcsMode,
  ThrsControlPcmChargeStatus,
  ThrsControlPcmChargingState,
  ThrsControlPcsMode,
  ThrsControlTankState,
} from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import {
  ControlComponentType,
  ControlDefinitionMap,
  ControllerStateComponentType,
  ControllerStateDefinitionMap,
  ParameterDefinitionMap,
  ParametersType,
  SensorComponentType,
  SensorDefinitionMap,
} from "@/modules/thrapp/types/thrs";
import { useIntervalFn } from "@vueuse/core";
import { computed, MaybeRef, ref, Ref, unref } from "vue";

export const randomizedNumber = (min: number, max: number) =>
  Math.floor(Math.random() * (max - min + 1)) + min;

export const randomizedState = <T>(possibleValues: T[]) =>
  possibleValues[Math.floor(Math.random() * possibleValues.length)];

export const randomizedRatio = () => Math.random();
export const randomizedDegree = () => Math.random() * 360;
export const randomizedBoolean = () => Math.random() < 0.5;

export const useRandomizedValue = <T>(valueFn: () => T, interval = 10_000) => {
  const value = ref<T>(valueFn());

  useIntervalFn(() => (value.value = valueFn()), interval);

  return value;
};

export const useRandomizedState = <T>(possibleValues: T[], interval = 10_000) =>
  useRandomizedValue(() => randomizedState(possibleValues), interval);

export const useDeltaT = (tIn: MaybeRef<number>, tOut: MaybeRef<number>) =>
  computed(() => unref(tOut) - unref(tIn));

export const useRandomizedNumber = (min: number, max: number, interval = 10_000) =>
  useRandomizedValue(() => randomizedNumber(min, max), interval);

export const useRandomizedRatio = (interval = 10_000) =>
  useRandomizedValue(randomizedRatio, interval);

export const useRandomizedDegree = (interval = 10_000) =>
  useRandomizedValue(randomizedDegree, interval);

export const useRandomizedBoolean = (interval = 10_000) =>
  useRandomizedValue(randomizedBoolean, interval);

export type ValueFactory<T extends Record<string, unknown>> = {
  [K in keyof T]: () => Ref<T[K] | undefined>;
};

export type StampedObject<T extends Record<string, unknown>> = {
  [K in keyof T]: Stamped<T[K] extends Ref<infer U> ? U : T[K]>;
};

const generateAlarms = () => {
  // Use different chances to prevent it being in alarm always
  const anyFailureActive = useRandomizedValue(() => Math.random() < 0.01, 10_000);
  const anyWarningActive = useRandomizedValue(() => Math.random() < 0.01, 10_000);
  const feedbackFailure = useRandomizedValue(() => Math.random() < 0.01, 10_000);
  const externalOutOfRange = useRandomizedValue(() => Math.random() < 0.01, 10_000);

  return {
    anyFailureActive: stamp(anyFailureActive),
    anyWarningActive: stamp(anyWarningActive),
    feedbackFailure: stamp(feedbackFailure),
    externalOutOfRange: stamp(externalOutOfRange),
  };
};

export const SENSOR_VALUES_FACTORY: ValueFactory<SensorDefinitionMap> = {
  [SensorComponentType.Temperature]: () => {
    const temperature = useRandomizedNumber(20, 100);
    return computed(() => ({ temperature: stamp(temperature) }));
  },
  [SensorComponentType.CalculatedTemperature]: () => {
    const temperature = useRandomizedNumber(20, 100);
    return computed(() => ({ temperature: stamp(temperature) }));
  },
  [SensorComponentType.Pressure]: () => {
    const pressure = useRandomizedNumber(1, 10);
    return computed(() => ({ pressure: stamp(pressure) }));
  },
  [SensorComponentType.Flow]: () => {
    const flow = useRandomizedNumber(1, 10);
    const temperature = useRandomizedNumber(20, 100);
    const quantity = useRandomizedNumber(0, 1000);
    return computed(() => ({
      flow: stamp(flow),
      temperature: stamp(temperature),
      quantity: stamp(quantity),
    }));
  },
  [SensorComponentType.FlowOnly]: () => {
    const flow = useRandomizedNumber(1, 10);
    return computed(() => ({ flow: stamp(flow) }));
  },
  [SensorComponentType.Level]: () => {
    const level = useRandomizedNumber(0, 100);
    return computed(() => ({ level: stamp(level) }));
  },
  [SensorComponentType.LevelSwitch]: () => {
    const empty = useRandomizedBoolean();
    return computed(() => ({ empty: stamp(empty) }));
  },
  [SensorComponentType.Pcs]: () => {
    const mode = useRandomizedState([
      ThrsControlPcsMode.Maneuvering,
      ThrsControlPcsMode.Off,
      ThrsControlPcsMode.Propulsion,
      ThrsControlPcsMode.Regeneration,
    ]);
    return computed(() => ({ mode: stamp(mode) }));
  },
  [SensorComponentType.Pump]: () => {
    const dutypoint = useRandomizedRatio();
    const on = useRandomizedBoolean();
    const flow = useRandomizedNumber(0, 10);
    const speed = useRandomizedNumber(0, 100);
    const opTime = useRandomizedNumber(0, 1000);
    const pressure = useRandomizedNumber(1, 10);
    const energyConsumption = useRandomizedNumber(0, 1000);
    const powerInput = useRandomizedNumber(0, 100);
    return computed(() => ({
      dutypoint: stamp(dutypoint),
      on: stamp(on),
      flow: stamp(flow),
      speed: stamp(speed),
      opTime: stamp(opTime),
      pressure: stamp(pressure),
      energyConsumption: stamp(energyConsumption),
      powerInput: stamp(powerInput),
      ...generateAlarms(),
    }));
  },
  [SensorComponentType.Thruster]: () => {
    const active = useRandomizedBoolean();
    return computed(() => ({ active: stamp(active) }));
  },
  [SensorComponentType.Valve]: () => {
    const positionRel = useRandomizedRatio();
    const positionAbs = useRandomizedDegree();
    return computed(() => ({
      positionRel: stamp(positionRel),
      positionAbs: stamp(positionAbs),
      ...generateAlarms(),
    }));
  },
  [SensorComponentType.HeatTransferDevice]: () => {
    const temperatureSupply = useRandomizedNumber(20, 100);
    const temperatureReturn = useRandomizedNumber(20, 100);

    const deltaT = computed(() => temperatureReturn.value - temperatureSupply.value);
    const flow = useRandomizedNumber(0, 10);
    const heat = useRandomizedNumber(0, 100);
    return computed(() => ({
      temperatureSupply: stampWithSource(temperatureSupply, "mock"),
      temperatureReturn: stampWithSource(temperatureReturn, "mock"),
      deltaT: stamp(deltaT),
      flow: stampWithSource(flow, "mock"),
      heat: stamp(heat),
    }));
  },
  [SensorComponentType.HeatPump]: () => {
    const temperature = useRandomizedNumber(30, 60);
    const compressorPower = useRandomizedNumber(0, 3000);
    const compressorCurrent = useRandomizedNumber(0, 15);
    const compressorSpeed = useRandomizedNumber(0, 100);
    const waterPumpSpeed = useRandomizedNumber(0, 100);
    return computed(() => ({
      temperature: stamp(temperature),
      compressorPower: stamp(compressorPower),
      compressorCurrent: stamp(compressorCurrent),
      compressorSpeed: stamp(compressorSpeed),
      waterPumpSpeed: stamp(waterPumpSpeed),
      systemDisabled: stamp(0),
      status: stamp(0b10),
      activeError: stamp(0),
    }));
  },
  [SensorComponentType.Pvt]: () => {
    const power = useRandomizedNumber(0, 1000);
    return computed(() => ({ power: stamp(power) }));
  },
  [SensorComponentType.CalculatedFlow]: () => {
    const flow = useRandomizedNumber(0, 10);
    return computed(() => ({ flow: stamp(flow) }));
  },
  [SensorComponentType.AdsorptionChiller]: () => {
    const operating = useRandomizedBoolean();
    const noError = useRandomizedBoolean();
    const freeCooling = useRandomizedBoolean();
    return computed(() => ({
      operating: stamp(operating),
      noError: stamp(noError),
      freeCooling: stamp(freeCooling),
    }));
  },
  [SensorComponentType.Brightloop]: () => {
    const active = useRandomizedBoolean();
    const maxChannelTemperature = useRandomizedNumber(0, 100);
    const power = useRandomizedNumber(0, 1000);
    return computed(() => ({
      active: stamp(active),
      maxChannelTemperature: stamp(maxChannelTemperature),
      power: stamp(power),
    }));
  },
  [SensorComponentType.BrightloopConverter]: () => {
    const active = useRandomizedBoolean();
    const cell01Temperature1 = useRandomizedNumber(0, 100);
    const cell01Temperature2 = useRandomizedNumber(0, 100);
    const cell02Temperature1 = useRandomizedNumber(0, 100);
    const cell02Temperature2 = useRandomizedNumber(0, 100);
    const power = useRandomizedNumber(0, 1000);
    return computed(() => ({
      active: stamp(active),
      cell01Temperature1: stamp(cell01Temperature1),
      cell01Temperature2: stamp(cell01Temperature2),
      cell02Temperature1: stamp(cell02Temperature1),
      cell02Temperature2: stamp(cell02Temperature2),
      power: stamp(power),
    }));
  },
  [SensorComponentType.Ugrid]: () => {
    const active = useRandomizedBoolean();
    const tempPowerStage = useRandomizedNumber(0, 100);
    const power = useRandomizedNumber(0, 1000);
    return computed(() => ({
      active: stamp(active),
      tempPowerStage: stamp(tempPowerStage),
      power: stamp(power),
    }));
  },
  [SensorComponentType.PropulsionDrive]: () => {
    const active = useRandomizedBoolean();
    const tempPowerStage = useRandomizedNumber(0, 100);
    const power = useRandomizedNumber(0, 1000);
    return computed(() => ({
      active: stamp(active),
      tempPowerStage: stamp(tempPowerStage),
      power: stamp(power),
    }));
  },
  [SensorComponentType.ShorePowerConverter]: () => {
    const active = useRandomizedBoolean();
    const esiIgbtMaxTemperature = useRandomizedNumber(0, 100);
    const esiIgbtMinTemperature = useRandomizedNumber(0, 100);
    const esiTransformerTemperature = useRandomizedNumber(0, 100);
    const power = useRandomizedNumber(0, 1000);
    return computed(() => ({
      active: stamp(active),
      esiIgbtMaxTemperature: stamp(esiIgbtMaxTemperature),
      esiIgbtMinTemperature: stamp(esiIgbtMinTemperature),
      esiTransformerTemperature: stamp(esiTransformerTemperature),
      power: stamp(power),
    }));
  },
  [SensorComponentType.BrightloopGroup]: () => {
    const anyActive = useRandomizedBoolean();
    const maxChannelTemperature = useRandomizedNumber(0, 100);
    const totalPower = useRandomizedNumber(0, 4000);
    return computed(() => ({
      anyActive: stamp(anyActive),
      maxChannelTemperature: stamp(maxChannelTemperature),
      totalPower: stamp(totalPower),
    }));
  },
  [SensorComponentType.UgridGroup]: () => {
    const anyActive = useRandomizedBoolean();
    const maxTempPowerStage = useRandomizedNumber(0, 100);
    const totalPower = useRandomizedNumber(0, 2000);
    return computed(() => ({
      anyActive: stamp(anyActive),
      maxTempPowerStage: stamp(maxTempPowerStage),
      totalPower: stamp(totalPower),
    }));
  },
  [SensorComponentType.ShorePowerGroup]: () => {
    const anyActive = useRandomizedBoolean();
    const maxEsiTransformerTemperature = useRandomizedNumber(0, 100);
    const minEsiIgbtMinTemperature = useRandomizedNumber(0, 100);
    const maxEsiIgbtMaxTemperature = useRandomizedNumber(0, 100);
    const totalPower = useRandomizedNumber(0, 4000);
    return computed(() => ({
      anyActive: stamp(anyActive),
      maxEsiTransformerTemperature: stamp(maxEsiTransformerTemperature),
      minEsiIgbtMinTemperature: stamp(minEsiIgbtMinTemperature),
      maxEsiIgbtMaxTemperature: stamp(maxEsiIgbtMaxTemperature),
      totalPower: stamp(totalPower),
    }));
  },
  [SensorComponentType.Pyranometer]: () => {
    const irradiance = useRandomizedNumber(0, 1000);
    return computed(() => ({ irradiance: stamp(irradiance) }));
  },
  [SensorComponentType.AmcsMode]: () => {
    return computed(() => ({ mode: stamp(MarpowerEnumAmcsMode.External) }));
  },
};

export const CONTROL_VALUES_FACTORY: ValueFactory<ControlDefinitionMap> = {
  [ControlComponentType.Pcm]: () => {
    const on = useRandomizedBoolean();
    return computed(() => ({ on: stamp(on) }));
  },
  [ControlComponentType.Pump]: () => {
    const on = useRandomizedBoolean();
    const dutypoint = useRandomizedNumber(0, 100);
    return computed(() => ({
      on: stamp(on),
      dutypoint: stamp(dutypoint),
    }));
  },
  [ControlComponentType.Heatpump]: () => {
    const on = useRandomizedBoolean();
    const temperatureSetpoint = useRandomizedNumber(0, 100);
    return computed(() => ({
      on: stamp(on),
      temperatureSetpoint: stamp(temperatureSetpoint),
    }));
  },
  [ControlComponentType.Valve]: () => {
    const setpoint = useRandomizedNumber(0, 100);
    return computed(() => ({
      setpoint: stamp(setpoint),
    }));
  },
  [ControlComponentType.AdsorptionChiller]: () => {
    const enable = useRandomizedBoolean();
    return computed(() => ({
      enable: stamp(enable),
    }));
  },
};
export const CONTROLLER_VALUE_VALUES_FACTORY: ValueFactory<ControllerStateDefinitionMap> = {
  [ControllerStateComponentType.DhwTanksController]: () => {
    const states = [
      ThrsControlTankState.Boosting,
      ThrsControlTankState.Disabled,
      ThrsControlTankState.InUse,
      ThrsControlTankState.NeedsBoost,
      ThrsControlTankState.NeedsFill,
      ThrsControlTankState.Standby,
    ];
    const tank1State = useRandomizedState(states);
    const tank2State = useRandomizedState(states);
    const tank3State = useRandomizedState(states);
    const timeToFill = useRandomizedNumber(0, 1000);
    const timeToHot = useRandomizedNumber(0, 1000);

    return computed(() => ({
      tank1State: stamp(tank1State),
      tank2State: stamp(tank2State),
      tank3State: stamp(tank3State),
      timeToFill: stamp(timeToFill),
      timeToHot: stamp(timeToHot),
    }));
  },
  [ControllerStateComponentType.PIDController]: () => {
    const target = useRandomizedNumber(0, 100);
    const measurement = useRandomizedNumber(0, 100);
    const output = useRandomizedNumber(0, 100);
    const error = useRandomizedNumber(-50, 50);
    const enabled = useRandomizedBoolean();
    const tuning = computed<PID>(() => [1, 2, 3]);
    const components = computed<PID>(() => [1, 2, 3]);

    return computed(() => ({
      target: stamp(target),
      measurement: stamp(measurement),
      output: stamp(output),
      error: stamp(error),
      enabled: stamp(enabled),
      tuning: stamp(tuning),
      components: stamp(components),
    }));
  },

  [ControllerStateComponentType.PcmChargeController]: () => {
    const chargingState = useRandomizedState([
      ThrsControlPcmChargingState.Charging,
      ThrsControlPcmChargingState.Discharging,
      ThrsControlPcmChargingState.Idle,
    ]);
    const chargeStatus = useRandomizedState([
      ThrsControlPcmChargeStatus.Unknown,
      ThrsControlPcmChargeStatus.Empty,
      ThrsControlPcmChargeStatus.Intermediate,
      ThrsControlPcmChargeStatus.Full,
    ]);
    const charge = useRandomizedRatio();
    const energy = useRandomizedNumber(0, 25_200_000);
    return computed(() => ({
      chargingState: stamp(chargingState),
      chargeStatus: stamp(chargeStatus),
      charge: stamp(charge),
      energy: stamp(energy),
    }));
  },
};

export const PARAMETER_VALUES_FACTORY: ValueFactory<ParameterDefinitionMap> = {
  [ParametersType.Dutypoint]: () => useRandomizedRatio(),
  [ParametersType.Enabled]: () => useRandomizedBoolean(),
  [ParametersType.Flow]: () => useRandomizedNumber(0, 10),
  [ParametersType.FlowControl]: () => useRandomizedRatio(),
  [ParametersType.FlowRatio]: () => useRandomizedRatio(),
  [ParametersType.Level]: () => useRandomizedNumber(0, 100),
  [ParametersType.Ratio]: () => useRandomizedRatio(),
  [ParametersType.Temperature]: () => useRandomizedNumber(20, 100),
  [ParametersType.Tuning]: () => computed(() => [1, 2, 3]),
  [ParametersType.dT]: () => useRandomizedNumber(-20, 20),
  [ParametersType.Duration]: () => useRandomizedNumber(0, 900),
  [ParametersType.Power]: () => useRandomizedNumber(0, 5000),
};

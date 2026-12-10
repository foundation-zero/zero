import { ControlStatus } from "@/modules/thrapp/stores/automation";
import {
  ControlComponentType,
  ControllerStateComponentType,
  ParametersType,
  SensorComponentType,
} from "@/modules/thrapp/types/thrs";
import { BoilerTankStateField, MimicComponentType } from ".";
import { TooltipComponentContext } from "../components/tooltip";
import { HeatExchangerPortOrientation } from "../mimics/components/heat-exchanger";
import { ModuleField } from "../mimics/providers";
import { MimicKey } from "../router/mimics";
import type { DcConverterGroup, PvtGroup } from "../state";

export type ComponentFields<
  Type extends
    | ControlComponentType
    | SensorComponentType
    | ParametersType
    | ControllerStateComponentType,
> = Record<MimicComponentType, Record<string, Type>>;

export type ComponentTypeFields<
  Type extends
    | ControlComponentType
    | SensorComponentType
    | ParametersType
    | ControllerStateComponentType,
  Fields extends ComponentFields<Type>,
> = Fields;

export type SensorFields<Fields extends ComponentFields<SensorComponentType>> = ComponentTypeFields<
  SensorComponentType,
  Fields
>;

export type ControlFields<Fields extends ComponentFields<ControlComponentType>> =
  ComponentTypeFields<ControlComponentType, Fields>;

export type ControllerStateFields<Fields extends ComponentFields<ControllerStateComponentType>> =
  ComponentTypeFields<ControllerStateComponentType, Fields>;

export type ParameterFields<Fields extends ComponentFields<ParametersType>> = ComponentTypeFields<
  ParametersType,
  Fields
>;

export type SourceFields<
  Fields extends {
    [Type in MimicComponentType]:
      | SensorComponentType
      | ControlComponentType
      | ParametersType
      | undefined
      | null;
  },
> = Fields;

export type CustomFields<Fields extends Record<MimicComponentType, Record<string, unknown>>> =
  Fields;

export type SensorFieldDefinitions = SensorFields<{
  [MimicComponentType.Pcm]: {
    heatTransfer: SensorComponentType.HeatTransferDevice;
    freshwaterHeatTransfer?: SensorComponentType.HeatTransferDevice;
  };
  [MimicComponentType.BoilerTank]: {
    level: SensorComponentType.Level;
    temperature: SensorComponentType.Temperature;
    boostSupplyValve: SensorComponentType.Valve;
    boostReturnValve: SensorComponentType.Valve;
    supplyValve: SensorComponentType.Valve;
    dischargeValve: SensorComponentType.Valve;
    boostingSupply: SensorComponentType.Temperature;
    levelSwitch: SensorComponentType.LevelSwitch;
  };
  [MimicComponentType.Pump]: EmptyObject;
  [MimicComponentType.ManualPump]: EmptyObject;
  [MimicComponentType.HeatExchanger]: EmptyObject;
  [MimicComponentType.PressureSensor]: EmptyObject;
  [MimicComponentType.PressureGauge]: EmptyObject;
  [MimicComponentType.TemperatureSensor]: EmptyObject;
  [MimicComponentType.FlowSensor]: EmptyObject;
  [MimicComponentType.LevelSensor]: EmptyObject;
  [MimicComponentType.LevelSwitch]: EmptyObject;
  [MimicComponentType.ManualValve]: EmptyObject;
  [MimicComponentType.MixValve]: EmptyObject;
  [MimicComponentType.CheckValve]: EmptyObject;
  [MimicComponentType.ExpansionValve]: EmptyObject;
  [MimicComponentType.ExpansionTank]: EmptyObject;
  [MimicComponentType.Pyranometer]: EmptyObject;
  [MimicComponentType.AirTrapVessel]: EmptyObject;
  [MimicComponentType.ThreeWaySwitchValve]: EmptyObject;
  [MimicComponentType.ExchangeCircuit]: EmptyObject;
  [MimicComponentType.DcConverter]: {
    heatTransfer: SensorComponentType.HeatTransferDevice;
  };
  [MimicComponentType.PropulsionDrive]: {
    heatTransfer: SensorComponentType.HeatTransferDevice;
  };
  [MimicComponentType.PropulsionCooler]: EmptyObject;
  [MimicComponentType.ShorePowerConverter]: {
    heatTransfer: SensorComponentType.HeatTransferDevice;
  };
  [MimicComponentType.ConnectingCircuit]: EmptyObject;
  [MimicComponentType.FreshwaterCircuit]: {
    flowIn:
      | SensorComponentType.Flow
      | SensorComponentType.FlowOnly
      | SensorComponentType.CalculatedFlow;
    flowOut:
      | SensorComponentType.Flow
      | SensorComponentType.FlowOnly
      | SensorComponentType.CalculatedFlow;
    tIn: SensorComponentType.Temperature | SensorComponentType.CalculatedTemperature;
    tOut: SensorComponentType.Temperature;
  };
  [MimicComponentType.SeawaterCircuit]: {
    heatTransfer?: SensorComponentType.HeatTransferDevice;
  };
  [MimicComponentType.HeatPump]: {
    heatTransfer: SensorComponentType.HeatTransferDevice;
  };
  [MimicComponentType.HVAC]: EmptyObject;
  [MimicComponentType.SwitchValve]: EmptyObject;
  [MimicComponentType.FlowControlValve]: EmptyObject;
  [MimicComponentType.Pvt]: {
    heatTransfer: SensorComponentType.HeatTransferDevice;
  };
  [MimicComponentType.PowerConverter]: {
    /** Absent where only the converters' group has its heat measured, as for shore power. */
    heatTransfer?: SensorComponentType.HeatTransferDevice;
  };
  [MimicComponentType.PvtString]: EmptyObject;
  [MimicComponentType.Thruster]: {
    heatTransfer: SensorComponentType.HeatTransferDevice;
    pcs: SensorComponentType.Pcs;
  };
  [MimicComponentType.AdsorptionChiller]: {
    highTemperature: SensorComponentType.HeatTransferDevice;
    mediumTemperature: SensorComponentType.HeatTransferDevice;
    lowTemperature: SensorComponentType.HeatTransferDevice;
  };
}>;

export type ControlFieldDefinitions = ControlFields<{
  [MimicComponentType.Pcm]: EmptyObject;
  [MimicComponentType.BoilerTank]: EmptyObject;
  [MimicComponentType.Pump]: {
    pump: ControlComponentType.Pump;
  };
  [MimicComponentType.ManualPump]: EmptyObject;
  [MimicComponentType.HeatExchanger]: EmptyObject;
  [MimicComponentType.PressureSensor]: EmptyObject;
  [MimicComponentType.PressureGauge]: EmptyObject;
  [MimicComponentType.TemperatureSensor]: EmptyObject;
  [MimicComponentType.FlowSensor]: EmptyObject;
  [MimicComponentType.LevelSensor]: EmptyObject;
  [MimicComponentType.LevelSwitch]: EmptyObject;
  [MimicComponentType.ManualValve]: EmptyObject;
  [MimicComponentType.MixValve]: {
    valve: ControlComponentType.Valve;
  };
  [MimicComponentType.CheckValve]: EmptyObject;
  [MimicComponentType.ExpansionValve]: EmptyObject;
  [MimicComponentType.ExpansionTank]: EmptyObject;
  [MimicComponentType.Pyranometer]: EmptyObject;
  [MimicComponentType.AirTrapVessel]: EmptyObject;
  [MimicComponentType.ThreeWaySwitchValve]: {
    valve: ControlComponentType.Valve;
  };
  [MimicComponentType.HeatPump]: {
    heatpump: ControlComponentType.Heatpump;
  };
  [MimicComponentType.HVAC]: EmptyObject;
  [MimicComponentType.SwitchValve]: {
    valve: ControlComponentType.Valve;
  };
  [MimicComponentType.ExchangeCircuit]: EmptyObject;
  [MimicComponentType.DcConverter]: EmptyObject;
  [MimicComponentType.PropulsionDrive]: EmptyObject;
  [MimicComponentType.PropulsionCooler]: EmptyObject;
  [MimicComponentType.ShorePowerConverter]: EmptyObject;
  [MimicComponentType.FreshwaterCircuit]: EmptyObject;
  [MimicComponentType.SeawaterCircuit]: EmptyObject;
  [MimicComponentType.ConnectingCircuit]: EmptyObject;
  [MimicComponentType.FlowControlValve]: {
    valve: ControlComponentType.Valve;
  };
  [MimicComponentType.Pvt]: EmptyObject;
  [MimicComponentType.PowerConverter]: EmptyObject;
  [MimicComponentType.PvtString]: EmptyObject;
  [MimicComponentType.Thruster]: EmptyObject;
  [MimicComponentType.AdsorptionChiller]: {
    chiller: ControlComponentType.AdsorptionChiller;
  };
}>;

export type ControllerStateFieldDefinitions = ControllerStateFields<{
  [MimicComponentType.Pcm]: {
    chargeController: ControllerStateComponentType.PcmChargeController;
  };
  [MimicComponentType.BoilerTank]: {
    controller: ControllerStateComponentType.DhwTanksController;
  };
  [MimicComponentType.Pump]: {
    controller?: ControllerStateComponentType.PIDController;
  };
  [MimicComponentType.ManualPump]: EmptyObject;
  [MimicComponentType.HeatExchanger]: EmptyObject;
  [MimicComponentType.PressureSensor]: EmptyObject;
  [MimicComponentType.PressureGauge]: EmptyObject;
  [MimicComponentType.TemperatureSensor]: EmptyObject;
  [MimicComponentType.FlowSensor]: EmptyObject;
  [MimicComponentType.LevelSensor]: EmptyObject;
  [MimicComponentType.LevelSwitch]: EmptyObject;
  [MimicComponentType.ManualValve]: EmptyObject;
  [MimicComponentType.MixValve]: {
    controller?: ControllerStateComponentType.PIDController;
  };
  [MimicComponentType.CheckValve]: EmptyObject;
  [MimicComponentType.ExpansionValve]: EmptyObject;
  [MimicComponentType.ExpansionTank]: EmptyObject;
  [MimicComponentType.Pyranometer]: EmptyObject;
  [MimicComponentType.AirTrapVessel]: EmptyObject;
  [MimicComponentType.ThreeWaySwitchValve]: EmptyObject;
  [MimicComponentType.HeatPump]: EmptyObject;
  [MimicComponentType.HVAC]: EmptyObject;
  [MimicComponentType.SwitchValve]: EmptyObject;
  [MimicComponentType.ExchangeCircuit]: EmptyObject;
  [MimicComponentType.DcConverter]: EmptyObject;
  [MimicComponentType.PropulsionDrive]: EmptyObject;
  [MimicComponentType.PropulsionCooler]: EmptyObject;
  [MimicComponentType.ShorePowerConverter]: EmptyObject;
  [MimicComponentType.FreshwaterCircuit]: EmptyObject;
  [MimicComponentType.SeawaterCircuit]: EmptyObject;
  [MimicComponentType.ConnectingCircuit]: EmptyObject;
  [MimicComponentType.FlowControlValve]: EmptyObject;
  [MimicComponentType.Pvt]: EmptyObject;
  [MimicComponentType.PowerConverter]: EmptyObject;
  [MimicComponentType.PvtString]: EmptyObject;
  [MimicComponentType.Thruster]: EmptyObject;
  [MimicComponentType.AdsorptionChiller]: EmptyObject;
}>;

export type ParameterFieldDefinitions = ParameterFields<{
  [MimicComponentType.Pcm]: EmptyObject;
  [MimicComponentType.BoilerTank]: {
    minimumLevel: ParametersType.Level;
    maximumLevel: ParametersType.Level;
    minimumTemperature: ParametersType.Temperature;
    maximumTemperature: ParametersType.Temperature;
    enabled: ParametersType.Enabled;
  };
  [MimicComponentType.ExchangeCircuit]: EmptyObject;
  [MimicComponentType.DcConverter]: EmptyObject;
  [MimicComponentType.PropulsionDrive]: EmptyObject;
  [MimicComponentType.PropulsionCooler]: EmptyObject;
  [MimicComponentType.ShorePowerConverter]: EmptyObject;
  [MimicComponentType.FreshwaterCircuit]: EmptyObject;
  [MimicComponentType.SeawaterCircuit]: EmptyObject;
  [MimicComponentType.ConnectingCircuit]: EmptyObject;
  [MimicComponentType.Pump]: EmptyObject;
  [MimicComponentType.ManualPump]: EmptyObject;
  [MimicComponentType.HeatExchanger]: EmptyObject;
  [MimicComponentType.PressureSensor]: EmptyObject;
  [MimicComponentType.PressureGauge]: EmptyObject;
  [MimicComponentType.TemperatureSensor]: EmptyObject;
  [MimicComponentType.FlowSensor]: EmptyObject;
  [MimicComponentType.LevelSensor]: EmptyObject;
  [MimicComponentType.LevelSwitch]: EmptyObject;
  [MimicComponentType.ManualValve]: EmptyObject;
  [MimicComponentType.MixValve]: EmptyObject;
  [MimicComponentType.CheckValve]: EmptyObject;
  [MimicComponentType.ExpansionValve]: EmptyObject;
  [MimicComponentType.ExpansionTank]: EmptyObject;
  [MimicComponentType.Pyranometer]: EmptyObject;
  [MimicComponentType.AirTrapVessel]: EmptyObject;
  [MimicComponentType.ThreeWaySwitchValve]: EmptyObject;
  [MimicComponentType.HeatPump]: {
    temperatureSetpoint?: ParametersType.Temperature;
  };
  [MimicComponentType.HVAC]: EmptyObject;
  [MimicComponentType.SwitchValve]: EmptyObject;
  [MimicComponentType.FlowControlValve]: EmptyObject;
  [MimicComponentType.Pvt]: EmptyObject;
  [MimicComponentType.PowerConverter]: EmptyObject;
  [MimicComponentType.PvtString]: EmptyObject;
  [MimicComponentType.Thruster]: EmptyObject;
  [MimicComponentType.AdsorptionChiller]: EmptyObject;
}>;

export type PIDController<
  Type extends SensorComponentType.Temperature | SensorComponentType.Flow =
    | SensorComponentType.Temperature
    | SensorComponentType.Flow,
  Parameter extends ParametersType = Type extends SensorComponentType.Temperature
    ? ParametersType.Temperature
    : ParametersType.Flow | ParametersType.FlowControl,
> = {
  type: Type;
  controller: ModuleField<ControllerStateComponentType.PIDController>;
  measurement?: ModuleField<Type>;
  actuator?: ModuleField;
  target?: ModuleField<Parameter>;
  outputMinimum?: ModuleField<ParametersType>;
};

export type BoilerTankController = TooltipComponentContext<MimicComponentType.BoilerTank>;

export type CustomFieldDefinitions = CustomFields<{
  [MimicComponentType.Pcm]: EmptyObject;
  [MimicComponentType.BoilerTank]: {
    tankStateField: BoilerTankStateField;
  };
  [MimicComponentType.Pump]: {
    controllers?: PIDController[];
  };
  [MimicComponentType.ManualPump]: EmptyObject;
  [MimicComponentType.HeatExchanger]: {
    sideA: HeatExchangerPortOrientation;
    sideB: HeatExchangerPortOrientation;
    exchangeCircuit?: ExtractSourceFields<MimicComponentType.ExchangeCircuit>["source"];
  };
  [MimicComponentType.DcConverter]: {
    converters: ModuleField<SensorComponentType.Ugrid | SensorComponentType.Brightloop>[];
    group: DcConverterGroup;
    /** Sub-mimic showing the converters of this group one by one. */
    mimic?: MimicKey;
  };
  [MimicComponentType.PropulsionDrive]: EmptyObject;
  [MimicComponentType.PropulsionCooler]: EmptyObject;
  [MimicComponentType.ShorePowerConverter]: {
    converters: ModuleField<SensorComponentType.ShorePowerConverter>[];
    /** Sub-mimic showing the converters one by one. */
    mimic?: MimicKey;
  };
  [MimicComponentType.ConnectingCircuit]: {
    width?: number | string;
    height?: number | string;
    circuitName: string;
    modeModule?: keyof ControlStatus["modules"];
    /** Only show the modes of these targets of `modeModule`, e.g. one PVT group. */
    modeTargets?: (PvtGroup | DcConverterGroup)[];
    /** Its source's supply and return are named from the other module's side, so it comes in
     * at the return and goes out at the supply. */
    inverted?: boolean;
    /** Its source's flow is not the circuit's own, e.g. the PCM's flow for the fresh water loop. */
    unmeasuredFlow?: boolean;
    /** Key of the description that explains its heat. */
    heatDescription?: string;
  };
  [MimicComponentType.FreshwaterCircuit]: {
    width?: number | string;
    height?: number | string;
    modeModule?: keyof ControlStatus["modules"];
    circuitName: string;
  };
  [MimicComponentType.SeawaterCircuit]: {
    circuitName?: string;
  };
  [MimicComponentType.ExchangeCircuit]: {
    width?: number | string;
    height?: number | string;
    forceHeight?: boolean;
    circuitName: string;
    modeModule?: keyof ControlStatus["modules"];
  };
  [MimicComponentType.PressureSensor]: {
    controller?: PIDController;
  };
  [MimicComponentType.PressureGauge]: EmptyObject;
  [MimicComponentType.TemperatureSensor]: {
    controller?: PIDController;
  };
  [MimicComponentType.FlowSensor]: {
    controller?: PIDController;
  };
  [MimicComponentType.LevelSensor]: EmptyObject;
  [MimicComponentType.LevelSwitch]: EmptyObject;
  [MimicComponentType.ManualValve]: EmptyObject;
  [MimicComponentType.MixValve]: {
    controller?: PIDController<SensorComponentType.Temperature>;
  };
  [MimicComponentType.CheckValve]: EmptyObject;
  [MimicComponentType.ExpansionValve]: EmptyObject;
  [MimicComponentType.ExpansionTank]: EmptyObject;
  [MimicComponentType.Pyranometer]: EmptyObject;
  [MimicComponentType.AirTrapVessel]: EmptyObject;
  [MimicComponentType.ThreeWaySwitchValve]: EmptyObject;
  [MimicComponentType.HeatPump]: {
    controller?: PIDController;
  };
  [MimicComponentType.HVAC]: EmptyObject;
  [MimicComponentType.SwitchValve]: {
    tankController?: BoilerTankController;
  };
  [MimicComponentType.FlowControlValve]: {
    controller?: PIDController;
  };
  [MimicComponentType.Pvt]: {
    group: PvtGroup;
    mimic?: MimicKey;
  };
  [MimicComponentType.PowerConverter]: {
    /** A Brightloop's converters: its battery packs. */
    converters?: ModuleField<SensorComponentType.BrightloopConverter>[];
  };
  [MimicComponentType.PvtString]: EmptyObject;
  [MimicComponentType.Thruster]: {
    titleKey: "fwdTitle" | "aftTitle";
  };
  [MimicComponentType.AdsorptionChiller]: EmptyObject;
}>;

export type SourceFieldDefinitions = SourceFields<{
  [MimicComponentType.Pcm]: SensorComponentType.HeatTransferDevice;
  [MimicComponentType.Pump]: SensorComponentType.Pump;
  [MimicComponentType.ManualPump]: undefined;
  [MimicComponentType.HeatExchanger]: SensorComponentType.HeatTransferDevice;
  [MimicComponentType.PressureSensor]: SensorComponentType.Pressure;
  [MimicComponentType.PressureGauge]: undefined;
  [MimicComponentType.TemperatureSensor]: SensorComponentType.Temperature;
  [MimicComponentType.FlowSensor]: SensorComponentType.Flow | SensorComponentType.FlowOnly;
  [MimicComponentType.LevelSensor]: SensorComponentType.Level;
  [MimicComponentType.LevelSwitch]: SensorComponentType.LevelSwitch;
  [MimicComponentType.ManualValve]: undefined;
  [MimicComponentType.MixValve]: SensorComponentType.Valve;
  [MimicComponentType.CheckValve]: undefined;
  [MimicComponentType.ExpansionValve]: undefined;
  [MimicComponentType.ExpansionTank]: undefined;
  [MimicComponentType.Pyranometer]: SensorComponentType.Pyranometer;
  [MimicComponentType.AirTrapVessel]: undefined;
  [MimicComponentType.ThreeWaySwitchValve]: SensorComponentType.Valve;
  [MimicComponentType.HeatPump]: SensorComponentType.HeatPump;
  [MimicComponentType.HVAC]: SensorComponentType.HeatTransferDevice;
  [MimicComponentType.SwitchValve]: SensorComponentType.Valve;
  [MimicComponentType.FlowControlValve]: SensorComponentType.Valve;
  [MimicComponentType.BoilerTank]: undefined;
  [MimicComponentType.ExchangeCircuit]: SensorComponentType.HeatTransferDevice;
  [MimicComponentType.DcConverter]:
    | SensorComponentType.BrightloopGroup
    | SensorComponentType.UgridGroup;
  [MimicComponentType.PropulsionDrive]: SensorComponentType.PropulsionDrive;
  [MimicComponentType.PropulsionCooler]: SensorComponentType.HeatTransferDevice;
  [MimicComponentType.ShorePowerConverter]: SensorComponentType.ShorePowerGroup;
  [MimicComponentType.Pvt]: SensorComponentType.Pvt;
  [MimicComponentType.PowerConverter]:
    | SensorComponentType.Brightloop
    | SensorComponentType.Ugrid
    | SensorComponentType.ShorePowerConverter;
  [MimicComponentType.PvtString]: SensorComponentType.HeatTransferDevice;
  [MimicComponentType.Thruster]: SensorComponentType.Thruster;
  [MimicComponentType.AdsorptionChiller]: SensorComponentType.AdsorptionChiller;
  [MimicComponentType.FreshwaterCircuit]: undefined;
  [MimicComponentType.SeawaterCircuit]: SensorComponentType.Temperature;
  [MimicComponentType.ConnectingCircuit]: SensorComponentType.HeatTransferDevice;
}>;

export type Defined<P, T extends P | undefined> = T extends P ? T : P;

export type ExtractModuleFields<
  Fields extends Record<
    string,
    SensorComponentType | ControlComponentType | ParametersType | ControllerStateComponentType
  >,
> = {
  [K in keyof Fields]: undefined extends Fields[K]
    ? ModuleField<Exclude<Fields[K], undefined>> | undefined
    : ModuleField<Fields[K]>;
};

export type ExtractComponentFields<Type extends MimicComponentType> = ExtractSensorFields<Type> &
  ExtractControlFields<Type> &
  ExtractParameterFields<Type> &
  ExtractCustomFields<Type> &
  ExtractSourceFields<Type> &
  ExtractControllerStateFields<Type>;

const EMPTY_OBJECT = {};
type EmptyObject = typeof EMPTY_OBJECT;

export type ExtractSensorFields<Type extends MimicComponentType> = {
  sensors: ExtractModuleFields<SensorFieldDefinitions[Type]>;
};

export type ExtractControlFields<Type extends MimicComponentType> = {
  controls: ExtractModuleFields<ControlFieldDefinitions[Type]>;
};
export type ExtractControllerStateFields<Type extends MimicComponentType> = {
  controllerState: ExtractModuleFields<ControllerStateFieldDefinitions[Type]>;
};

export type ExtractParameterFields<Type extends MimicComponentType> = {
  parameters: ExtractModuleFields<ParameterFieldDefinitions[Type]>;
};

export type ExtractCustomFields<Type extends MimicComponentType> = {
  custom: CustomFieldDefinitions[Type];
};

export type ExtractSourceFields<
  Type extends MimicComponentType,
  SourceType extends SourceFieldDefinitions[Type] = SourceFieldDefinitions[Type],
> = {
  source: SourceType extends undefined
    ? ModuleField<"custom"> | undefined
    : SourceType extends null
      ? ModuleField<NonNullable<SourceType>> | undefined
      : ModuleField<NonNullable<SourceType>>;
};

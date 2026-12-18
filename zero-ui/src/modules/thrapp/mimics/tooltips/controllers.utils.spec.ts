import {
  ControlComponentType,
  ControllerStateComponentType,
  ParametersType,
  SensorComponentType,
} from "@/modules/thrapp/types/thrs";
import { describe, expect, it } from "vitest";
import { getField } from "../providers";
import { componentControllers } from "./controllers.utils";

const controllerKeys = (fields: Parameters<typeof componentControllers>[0]) =>
  componentControllers(fields).map(({ controller }) => controller[2]);

describe("componentControllers", () => {
  it("finds every controller driving a pump, from either pump it takes turns with", () => {
    const pump2 = getField(ControlComponentType.Pump, "drives", "drivesPump2");

    expect(controllerKeys([pump2])).toEqual([
      "drivesPumpControllerPropulsion",
      "drivesPumpControllerShorepower",
    ]);
  });

  it("links a controller's actuators, measurements and Target candidates", () => {
    const [heatDump] = componentControllers([
      getField(SensorComponentType.Temperature, "drives", "drivesTemperatureSupply"),
    ]);

    expect(heatDump).toEqual({
      type: SensorComponentType.Temperature,
      controller: [
        ControllerStateComponentType.PIDController,
        "drives",
        "drivesHeatDumpController",
        null,
      ],
      actuators: [[ControlComponentType.Valve, "drives", "drivesMixExchanger", null]],
      measurements: [[SensorComponentType.Temperature, "drives", "drivesTemperatureSupply", null]],
      targets: [
        [ParametersType.Temperature, "drives", "shorepowerMaximumSupplyTemperature", null],
        [ParametersType.Temperature, "drives", "propulsionMaximumSupplyTemperature", null],
      ],
      outputMinimum: undefined,
    });
  });

  it("links the Parameter of an output minimum", () => {
    const [dcFlow] = componentControllers([
      getField(ControlComponentType.Valve, "dhw", "dhwFlowcontrolDc"),
    ]);

    expect(dcFlow.outputMinimum).toEqual([
      ParametersType.FlowControl,
      "dhw",
      "dcFlowcontrolMinimumSetpoint",
      null,
    ]);
  });

  it("lists a controller once for a component it both drives and measures", () => {
    const pump = getField(ControlComponentType.Pump, "drives", "drivesPump1");

    expect(controllerKeys([pump, pump])).toHaveLength(2);
  });

  it("finds nothing for a component no controller links to", () => {
    expect(
      componentControllers([getField(SensorComponentType.Valve, "dhw", "placeholder")]),
    ).toEqual([]);
  });
});

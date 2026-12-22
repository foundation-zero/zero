import { ExtractSimulationValues } from "../types";
import { SIMULATION_INPUTS_DEFINITION } from "./simulation-inputs.generated";

type AllSimulationInputs = ExtractSimulationValues<typeof SIMULATION_INPUTS_DEFINITION>;

// The inputs of the simulation type that runs; those of the other types are null.
export type SimulationInputs = {
  [Component in keyof AllSimulationInputs]: AllSimulationInputs[Component] | null;
};

export type SimulatorStatus = {
  status: "AVAILABLE" | "RUNNING" | "STEPPING";
  // The thrs-control mode, a simulation type in snake_case.
  mode: string;
  simulationTime: string;
};

// The MQTT GraphQL API's answer to `SIMULATOR_QUERY`.
export type Simulator = {
  thrs: {
    simulator: {
      status: SimulatorStatus | null;
      simulationInputs: SimulationInputs | null;
    } | null;
  } | null;
};

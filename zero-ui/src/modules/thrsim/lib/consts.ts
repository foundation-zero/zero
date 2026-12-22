import { gql } from "@urql/vue";
import { SimulationComponentType, SimulationDefinitions, SimulationFields } from "../types";
import { SIMULATION_INPUTS_DEFINITION } from "./simulation-inputs.generated";

export * from "./consts.types";

export const SIMULATION_FIELDS: SimulationFields = {
  [SimulationComponentType.Pcs]: ["mode"],
  [SimulationComponentType.Temperature]: ["temperature"],
  [SimulationComponentType.OverpressureTemperature]: ["temperature", "overpressure"],
  [SimulationComponentType.Thruster]: ["heatFlow"],
  [SimulationComponentType.Boundary]: ["temperature", "flow"],
  [SimulationComponentType.HeatSource]: ["heatFlow"],
  [SimulationComponentType.ActiveHeatSource]: ["heatFlow"],
  [SimulationComponentType.Ugrid]: ["heatFlow"],
  [SimulationComponentType.PropulsionDrive]: ["heatFlow"],
  [SimulationComponentType.Flow]: ["flow"],
  [SimulationComponentType.HvacExchanger]: ["heatFlow", "maximumTemperature"],
  [SimulationComponentType.AdsorptionChiller]: ["freeCooling"],
  [SimulationComponentType.AmcsMode]: ["mode"],
};

// Each component with the fields of its type, the timestamp named as thrsim reads it.
const selection = (definitions: SimulationDefinitions): string =>
  Object.entries(definitions)
    .map(
      ([component, { componentType }]) =>
        `${component} { ${SIMULATION_FIELDS[componentType]
          .map((field) => `${field} { value timestamp: timeStamp }`)
          .join(" ")} }`,
    )
    .join("\n");

// The simulator on the MQTT GraphQL API. Its inputs type holds the inputs of every simulation
// type; the simulator publishes those of the type it runs, which the status names, and the
// others are null. Only a simulator in lockstep publishes a status.
export const SIMULATOR_QUERY = gql`
  query Simulator {
    thrs {
      simulator {
        status { status mode simulationTime }
        simulationInputs {
          ${selection(SIMULATION_INPUTS_DEFINITION)}
        }
      }
    }
  }
`;

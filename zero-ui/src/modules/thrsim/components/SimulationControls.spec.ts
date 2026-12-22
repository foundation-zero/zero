import { shallowMount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { reactive } from "vue";
import { SimulationInputs } from "../lib/consts.types";
import BoundaryControl from "./controls/BoundaryControl.vue";
import FlowControl from "./controls/FlowControl.vue";
import SimulationControls from "./SimulationControls.vue";

const store = reactive<{ simulationInputs: Partial<SimulationInputs> | undefined }>({
  simulationInputs: undefined,
});

vi.mock("../stores/simulation", () => ({ useSimulationStore: () => store }));

const boundary = { flow: { value: 7 }, temperature: { value: 50 } };

const controlCount = () => shallowMount(SimulationControls).element.children.length;

describe("simulation inputs of the running simulation", () => {
  beforeEach(() => {
    store.simulationInputs = undefined;
  });

  it("shows a control for each input the simulation has", () => {
    store.simulationInputs = {
      dhwDcSupply: boundary,
      dhwHotwaterDemand: { flow: { value: 40 } },
      thrustersSeawaterSupply: null,
    } as Partial<SimulationInputs>;

    const wrapper = shallowMount(SimulationControls);

    expect(wrapper.findComponent(BoundaryControl).props()).toMatchObject({
      componentName: "dhwDcSupply",
      values: boundary,
    });
    expect(wrapper.findComponent(FlowControl).props("componentName")).toBe("dhwHotwaterDemand");
    expect(wrapper.findAllComponents(BoundaryControl)).toHaveLength(1);
  });

  it("shows no control for the AMCS mode", () => {
    store.simulationInputs = {
      mode: { mode: { value: "EXTERNAL" } },
      dhwDcSupply: boundary,
    } as Partial<SimulationInputs>;

    expect(controlCount()).toBe(1);
  });

  it("shows no controls before the simulation inputs arrive", () => {
    expect(controlCount()).toBe(0);
  });
});

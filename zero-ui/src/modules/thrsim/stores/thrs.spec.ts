import { createTestingPinia } from "@pinia/testing";
import { setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref } from "vue";
import { useSimulationStore } from "./simulation";
import { simulationInputsForm } from "./thrs";

// used by the simulation store, which the simulation inputs form sends through
vi.mock(import("@urql/vue"), async (importOriginal) => ({
  ...(await importOriginal()),
  useQuery: vi.fn(() => ({ data: ref(), executeQuery: vi.fn() })) as never,
  useClientHandle: vi.fn(() => ({ client: {} })) as never,
}));

const stamp = <T>(value: T) => ({ value, timestamp: new Date() });

describe("simulation inputs form", () => {
  beforeEach(() => {
    setActivePinia(createTestingPinia());
  });

  it("sends the edited fields as the component's simulation inputs", async () => {
    const simulation = useSimulationStore();
    vi.mocked(simulation.setInputs).mockResolvedValue({} as never);
    const form = simulationInputsForm(
      "thrustersSeawaterSupply",
      ref({ temperature: stamp(20), flow: stamp(3) }),
      ["temperature", "flow"],
    );

    form.flow.value.value = 4;
    await form.submit();

    expect(simulation.setInputs).toHaveBeenCalledWith({
      thrustersSeawaterSupply: { flow: { value: 4 } },
    });
    expect(form.flow.isDirty.value).toBe(false);
  });

  it("keeps the edits and shows why sending failed", async () => {
    const simulation = useSimulationStore();
    vi.mocked(simulation.setInputs).mockResolvedValue({
      error: { message: "Out of range" },
    } as never);
    const form = simulationInputsForm(
      "thrustersSeawaterSupply",
      ref({ temperature: stamp(20), flow: stamp(3) }),
      ["temperature", "flow"],
    );

    form.flow.value.value = 400;
    await form.submit();

    expect(form.error.value).toBe("Out of range");
    expect(form.flow.isDirty.value).toBe(true);
    expect(form.isSubmitting.value).toBe(false);
  });
});

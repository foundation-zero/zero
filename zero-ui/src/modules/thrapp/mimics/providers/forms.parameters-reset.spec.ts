import { ParameterType } from "@/modules/thrapp/types/thrs";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { computed, ref } from "vue";
import { ModuleField } from ".";
import { createParametersResetContext } from "./forms.parameters-reset";

const DC_SETPOINT_DEFAULTS = {
  maximumSupplyTemperature: 63,
  recoveryTemperature: 60,
  warmupTemperature: 55,
  brightloopFlowSetpoint: 5,
  ugridFlowSetpoint: 15,
  idleMixPosition: 0.2,
  converterRunOn: 60,
};

const parameters = ref<Record<string, ParameterType | undefined>>({});
const setParameters = vi.fn();

vi.mock(".", async (importOriginal) => ({
  ...(await importOriginal()),
  getMimicDataProvider: () => ({
    getParameter: ([, , field]: ModuleField) => computed(() => parameters.value[field]),
    setParameters,
  }),
}));

describe("parameters reset", () => {
  beforeEach(() => {
    parameters.value = { ...DC_SETPOINT_DEFAULTS, heatDumpTuning: [0.5, 0.05, 0] };
    setParameters.mockReset().mockResolvedValue(undefined);
  });

  it("sets every setpoint, but no PID tuning, to its default in one go", async () => {
    parameters.value.maximumSupplyTemperature = 70;
    const form = createParametersResetContext("dc");

    expect(form.isResettable.value).toBe(true);
    await form.reset();

    expect(setParameters).toHaveBeenCalledExactlyOnceWith("dc", DC_SETPOINT_DEFAULTS);
  });

  it("is not resettable when the setpoints are at their defaults", () => {
    const form = createParametersResetContext("dc");

    expect(form.isResettable.value).toBe(false);
  });

  it("is not resettable while a setpoint is not loaded", () => {
    parameters.value.maximumSupplyTemperature = 70;
    parameters.value.recoveryTemperature = undefined;
    const form = createParametersResetContext("dc");

    expect(form.isResettable.value).toBe(false);
  });

  it("exposes the error message when the reset fails", async () => {
    setParameters.mockRejectedValue(new Error("Out of range"));
    parameters.value.maximumSupplyTemperature = 70;
    const form = createParametersResetContext("dc");

    await form.reset();

    expect(form.error.value).toContain("(Out of range)");
    expect(form.isResettable.value).toBe(true);
  });
});

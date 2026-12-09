import {
  ControllerStateComponentType,
  ParametersType,
  SensorComponentType,
} from "@/modules/thrapp/types/thrs";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { getField } from "../mimics/providers";
import { pidControllerTuning, selectParameter } from "./parameters.utils";

describe("pidControllerTuning", () => {
  it("names the controller and its tuning parameter in the module", () => {
    const transform = (value: number) => value * 2;

    expect(
      pidControllerTuning(
        "pvt",
        SensorComponentType.Temperature,
        "placeholder",
        "placeholder",
        transform,
      ),
    ).toEqual({
      type: SensorComponentType.Temperature,
      controller: getField(ControllerStateComponentType.PIDController, "pvt", "placeholder"),
      parameter: getField(ParametersType.Tuning, "pvt", "placeholder"),
      transform,
    });
  });
});

describe("selectParameter", () => {
  const scrollIntoView = vi.fn();
  let root: HTMLElement;

  const row = (field: string, height = 40) => {
    const item = document.createElement("li");
    item.dataset.parameter = field;
    Object.defineProperty(item, "offsetHeight", { value: height });
    return item;
  };
  const flushMutations = () => Promise.resolve();

  beforeEach(() => {
    vi.useFakeTimers();
    Element.prototype.scrollIntoView = scrollIntoView;
    window.innerHeight = 800;
    root = document.createElement("section");
    document.body.append(root);
  });

  afterEach(() => {
    vi.useRealTimers();
    root.remove();
  });

  it("scrolls the parameter's row to the middle and highlights it for a moment", () => {
    const warmup = row("warmupTemperature");
    root.append(row("recoveryTemperature"), warmup);

    selectParameter(root, "warmupTemperature");

    expect(scrollIntoView).toHaveBeenCalledWith({ behavior: "smooth", block: "center" });
    expect(scrollIntoView.mock.contexts[0]).toBe(warmup);
    expect(warmup.dataset.selected).toBe("");
    vi.advanceTimersByTime(2_500);
    expect(warmup.dataset.selected).toBeUndefined();
  });

  it("shows the top of a row taller than half the screen", () => {
    root.append(row("pid", 600));

    selectParameter(root, "pid");

    expect(scrollIntoView).toHaveBeenCalledWith({ behavior: "smooth", block: "start" });
  });

  it("waits for the row of a page that renders after its data arrives", async () => {
    selectParameter(root, "warmupTemperature");
    expect(scrollIntoView).not.toHaveBeenCalled();

    root.append(row("recoveryTemperature"));
    await flushMutations();
    expect(scrollIntoView).not.toHaveBeenCalled();

    const warmup = row("warmupTemperature");
    root.append(warmup);
    await flushMutations();
    expect(warmup.dataset.selected).toBe("");
  });

  it("stops waiting when asked to", async () => {
    const stop = selectParameter(root, "warmupTemperature");

    stop();
    root.append(row("warmupTemperature"));
    await flushMutations();

    expect(scrollIntoView).not.toHaveBeenCalled();
  });

  it("gives up on a row that never appears", async () => {
    selectParameter(root, "warmupTemperature");

    vi.advanceTimersByTime(10_000);
    root.append(row("warmupTemperature"));
    await flushMutations();

    expect(scrollIntoView).not.toHaveBeenCalled();
  });
});

import { describe, expect, it } from "vitest";
import { HEAT_PUMP_ACTIVE_ERROR_BITS, HEAT_PUMP_STATUS_BITS } from "./heat-pump.consts";
import { setBits } from "./heat-pump.utils";

describe("setBits", () => {
  it("names the set bits of the communication status", () => {
    expect(setBits(0b1010, HEAT_PUMP_STATUS_BITS)).toEqual([
      "heatPumpStatus.connected",
      "heatPumpStatus.inError",
    ]);
  });

  it("names the set bits of the active error, up to the register's highest bit", () => {
    expect(setBits(32770, HEAT_PUMP_ACTIVE_ERROR_BITS)).toEqual([
      "heatPumpActiveError.splitError",
      "heatPumpActiveError.cumulativeError",
    ]);
  });

  it("gives a set bit without a name as its number", () => {
    expect(setBits(0b100, HEAT_PUMP_ACTIVE_ERROR_BITS)).toEqual([2]);
  });

  it("gives no bits for zero", () => {
    expect(setBits(0, HEAT_PUMP_STATUS_BITS)).toEqual([]);
  });
});

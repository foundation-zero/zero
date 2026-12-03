import i18n from "@/i18n";
import { DerivedValue, getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import { demoNumber, withDemo } from "../../../lib/demo.utils";
import ConningDemoProvider from "../../demo-provider/ConningDemoProvider.vue";
import { getChargingFlow, toChargingState } from "../../energy";
import BatteryBank from "./BatteryBank.vue";
import BatteryBankChargingState from "./BatteryBankChargingState.vue";
import BatteryBankGauge from "./BatteryBankGauge.vue";
import BatteryBankName from "./BatteryBankName.vue";
import BatteryBankStrings from "./BatteryBankStrings.vue";
import BatteryConnection from "./BatteryConnection.vue";

/** A state of charge that is always 26% in the demo. */
const stateOfCharge = withDemo(
  getField(SensorComponentType.Temperature, "thrusters", "placeholder"),
  demoNumber(0.26, 0.26),
);

const mountGauge = (chargingState?: "charging" | "discharging" | "idle") =>
  mount(
    () =>
      h(ConningDemoProvider, () =>
        h(DerivedValue, { value: chargingState }, () => h(BatteryBankGauge, { stateOfCharge })),
      ),
    { global: { plugins: [i18n] } },
  );

/** The bar's fill: the second of its two segments, above the reserve. */
const fill = (chargingState?: "charging" | "discharging" | "idle") =>
  mountGauge(chargingState).findAll(".bg-linear-to-t")[1];

const mountConnection = (chargingState: string | undefined, side: "port" | "starboard") =>
  mount(() =>
    h("svg", [
      h(DerivedValue, { value: chargingState }, () => h(BatteryConnection, { x: 10, y: 20, side })),
    ]),
  ).get("g");

describe("BatteryBank", () => {
  test("is named by its bank's number, so screen readers tell the banks' meters apart", () => {
    const wrapper = mount(
      () => h(BatteryBank, { x: 0, y: 0 }, () => h(BatteryBankName, () => "41")),
      { global: { plugins: [i18n] } },
    );
    const name = wrapper.get("h4");

    expect(wrapper.get("section").attributes("aria-labelledby")).toBe(name.attributes("id"));
    expect(name.text()).toMatch(/^Bank\s41$/);
  });
});

describe("BatteryBankChargingState", () => {
  test.each([
    ["charging", "Charging"],
    ["discharging", "Discharging"],
    ["idle", "Idle"],
    [undefined, "Unknown"],
  ] as const)("tells screen readers a bank is %s", (chargingState, text) => {
    const wrapper = mount(
      () => h(DerivedValue, { value: chargingState }, () => h(BatteryBankChargingState)),
      { global: { plugins: [i18n] } },
    );

    expect(wrapper.get(".sr-only").text()).toBe(text);
  });
});

describe("BatteryBankGauge", () => {
  test("shows the bank's state of charge as an upright meter", () => {
    const meter = mountGauge().get("[role=meter]");

    expect(meter.attributes()).toMatchObject({
      "aria-label": "State of charge",
      "aria-valuenow": "26",
    });
    expect((fill().element as HTMLElement).style.height).toBe("calc(26% - 0px)");
  });

  test.each([
    ["charging", "from-energy-generation-low"],
    ["discharging", "from-energy-consumption-low"],
    ["idle", "from-energy-netto-low"],
    [undefined, "from-energy-netto-low"],
  ] as const)("fills a bank that is %s with %s", (chargingState, colour) => {
    expect(fill(chargingState).classes()).toContain(colour);
  });
});

describe("BatteryBankStrings", () => {
  test("shows how many battery strings the bank holds", () => {
    const wrapper = mount(BatteryBankStrings, {
      props: { strings: 9 },
      global: { plugins: [i18n] },
    });

    expect(wrapper.text()).toBe("9x");
  });
});

describe("BatteryConnection", () => {
  test.each(["charging", "discharging", "idle"])("shows a bank %s", (state) => {
    expect(mountConnection(state, "port").attributes("data-charging-state")).toBe(state);
  });

  test("turns round for a bank to starboard, so its arrows point the right way", () => {
    expect(mountConnection("idle", "port").attributes("transform")).toBe("translate(10 20)");
    expect(mountConnection("idle", "starboard").attributes("transform")).toMatch(/rotate\(180\)/);
  });
});

describe("toChargingState", () => {
  test("accepts only a battery's charging states", () => {
    expect(toChargingState("charging")).toBe("charging");
    expect(toChargingState("full")).toBeUndefined();
    expect(toChargingState("toString")).toBeUndefined();
    expect(toChargingState(0.5)).toBeUndefined();
  });
});

describe("getChargingFlow", () => {
  test("fills while a battery charges, drains while it supplies, and holds otherwise", () => {
    expect(getChargingFlow("charging")).toBe("filling");
    expect(getChargingFlow("discharging")).toBe("draining");
    expect(getChargingFlow("idle")).toBeUndefined();
    expect(getChargingFlow(undefined)).toBeUndefined();
  });
});

import i18n from "@/i18n";
import { DerivedValue } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h, type Component } from "vue";
import HeelGauge from "./HeelGauge.vue";
import RudderGauge from "./RudderGauge.vue";

const mountGauge = (gauge: Component, value: number | undefined) =>
  mount(() => h(DerivedValue, { value }, () => h(gauge)), { global: { plugins: [i18n] } });

const needleOf = (wrapper: ReturnType<typeof mountGauge>) =>
  wrapper.find("path.fill-brand").attributes("transform");

const mountInField = (gauge: Component, angle: number | null) =>
  mount(() => h(DerivedValue, { value: 20 }, () => h(gauge, { angle })), {
    global: { plugins: [i18n] },
  });

describe.each([RudderGauge, HeelGauge])("%o with its own angle", (gauge) => {
  test("reads out its own angle rather than the field around it", () => {
    const wrapper = mountInField(gauge, -10);

    expect(wrapper.text()).toContain("10°");
    expect(wrapper.text()).not.toContain("20°");
  });

  test("shows neither a pointer nor a value for an explicit null", () => {
    const wrapper = mountInField(gauge, null);

    expect(wrapper.find("path.fill-brand").exists()).toBe(false);
    expect(wrapper.text()).not.toContain("20°");
  });
});

describe("RudderGauge", () => {
  test("turns the needle 3° per degree of rudder, to the left for port", () => {
    const wrapper = mountGauge(RudderGauge, -10);

    expect(needleOf(wrapper)).toMatch(/^rotate\(30\) /);
    expect(wrapper.text()).toContain("10°");
    expect(wrapper.text()).toContain("P");
  });

  test("keeps the needle on the scale", () => {
    expect(needleOf(mountGauge(RudderGauge, 60))).toMatch(/^rotate\(-135\) /);
  });

  test("labels 10°, 20° and 30° on both sides", () => {
    const labels = mountGauge(RudderGauge, 0)
      .findAll("text")
      .map((text) => text.text());

    expect(labels).toEqual(["10", "10", "20", "20", "30", "30"]);
  });

  test("draws no needle without a rudder angle", () => {
    const wrapper = mountGauge(RudderGauge, undefined);

    expect(wrapper.find("path.fill-brand").exists()).toBe(false);
  });
});

describe("HeelGauge", () => {
  test("leans the boat and its keel clockwise for a negative heel, to starboard", () => {
    const wrapper = mountGauge(HeelGauge, -12);

    expect(wrapper.get("g[transform^='rotate']").attributes("transform")).toBe("rotate(12)");
    expect(wrapper.find("path.fill-brand").exists()).toBe(true);
    expect(wrapper.text()).toContain("-12°");
  });

  test("labels the scale from -45° on the left to 45° on the right", () => {
    const labels = mountGauge(HeelGauge, 0)
      .findAll("text")
      .map((text) => text.text());

    expect(labels).toEqual(["-45", "0", "45"]);
  });

  test("keeps the boat upright and leaves the keel out without a heel", () => {
    const wrapper = mountGauge(HeelGauge, undefined);

    expect(wrapper.get("g[transform^='rotate']").attributes("transform")).toBe("rotate(0)");
    expect(wrapper.find("path.fill-brand").exists()).toBe(false);
  });
});

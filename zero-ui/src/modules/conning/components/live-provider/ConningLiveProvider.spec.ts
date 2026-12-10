import i18n from "@/i18n";
import { mqttGraphqlClient } from "@/modules/thrapp/graphql/client";
import { getField, SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { flushPromises, mount } from "@vue/test-utils";
import { describe, expect, test, vi } from "vitest";
import { h } from "vue";
import { withLive } from "../../lib/live.utils";
import ConningLiveProvider from "./ConningLiveProvider.vue";

vi.mock("@/modules/loads/graphql/client", () => ({
  default: { query: vi.fn(() => ({ toPromise: () => Promise.resolve({ data: undefined }) })) },
  LOADS_CONTEXT: {},
}));

vi.mock("@/modules/thrapp/graphql/client", () => ({
  mqttGraphqlClient: {
    query: vi.fn(() => ({ toPromise: () => Promise.resolve({ data: { power: 26_000 } }) })),
  },
  mqttGraphqlContext: {},
}));

const placeholder = () => getField(SensorComponentType.Pcs, "thrusters", "placeholder");

const renderPower = (source: ReturnType<typeof placeholder>) =>
  h(SensorValue, { source }, () => h(FieldRenderer.Power, { formatOptions: {} }));

describe("ConningLiveProvider", () => {
  test("shows a source's live value, and leaves a source without one unknown", async () => {
    const live = withLive(placeholder(), (data) => (data as { power?: number } | undefined)?.power);

    const wrapper = mount(
      () => h(ConningLiveProvider, null, () => [renderPower(live), renderPower(placeholder())]),
      { global: { plugins: [i18n] } },
    );
    await flushPromises();

    expect(mqttGraphqlClient.query).toHaveBeenCalledOnce();
    expect(wrapper.text()).toBe("26kW-");
    wrapper.unmount();
  });
});

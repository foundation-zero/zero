import i18n from "@/i18n";
import { ThrsControlPcsMode } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { DerivedValue, getField, SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import { demoNumber, withDemo } from "../../../lib/demo.utils";
import ConningDemoProvider from "../../demo-provider/ConningDemoProvider.vue";
import ThrusterDial from "./ThrusterDial.vue";
import ThrusterDialAzimuth from "./ThrusterDialAzimuth.vue";
import ThrusterDialDisc from "./ThrusterDialDisc.vue";
import ThrusterDialFill from "./ThrusterDialFill.vue";
import ThrusterDialPod from "./ThrusterDialPod.vue";

const placeholder = () =>
  getField(SensorComponentType.PropulsionDrive, "propulsionDrive", "placeholder");

/** A thruster turned to 180° that uses or regenerates 100 kW, of the 400 kW it can reach. */
const azimuth = withDemo(placeholder(), demoNumber(180, 180));
const power = withDemo(placeholder(), demoNumber(100e3, 100e3));

const mountDial = (mode?: ThrsControlPcsMode, azimuthSource = azimuth) =>
  mount(
    () =>
      h(ConningDemoProvider, () =>
        h(DerivedValue, { value: mode }, () =>
          h(ThrusterDial, { x: 10, y: 20, maxPower: 400e3 }, () => [
            h(ThrusterDialDisc, () => [
              h(SensorValue, { source: power }, () => h(ThrusterDialFill)),
              h(SensorValue, { source: azimuthSource }, () =>
                h(ThrusterDialAzimuth, () =>
                  h(FieldRenderer.Number, { formatOptions: { maximumFractionDigits: 0 } }),
                ),
              ),
            ]),
            h(SensorValue, { source: azimuthSource }, () => h(ThrusterDialPod, { power: 100e3 })),
          ]),
        ),
      ),
    { global: { plugins: [i18n] } },
  );

const pod = (mode?: ThrsControlPcsMode) => mountDial(mode).get("g[transform^=rotate]");
const fill = (mode?: ThrsControlPcsMode) => mountDial(mode).get(".bg-linear-to-t");

describe("ThrusterDial", () => {
  test("shows the azimuth and turns its pod to it", () => {
    const dial = mountDial(ThrsControlPcsMode.Propulsion);

    expect(dial.text()).toBe("180");
    expect(dial.find("span.relative > svg").exists()).toBe(true);
    expect(pod(ThrsControlPcsMode.Propulsion).attributes("transform")).toBe(
      "rotate(180 29.69 29.69)",
    );
  });

  test("turns its pod anticlockwise for a negative azimuth", () => {
    const dial = mountDial(
      ThrsControlPcsMode.Maneuvering,
      withDemo(placeholder(), demoNumber(-90, -90)),
    );

    expect(dial.text()).toBe("-90");
    expect(dial.get("g[transform^=rotate]").attributes("transform")).toBe(
      "rotate(-90 29.69 29.69)",
    );
  });

  test.each([
    [ThrsControlPcsMode.Propulsion, "fill-energy-consumption-high", "from-energy-consumption-low"],
    [ThrsControlPcsMode.Maneuvering, "fill-energy-consumption-high", "from-energy-consumption-low"],
    [ThrsControlPcsMode.Regeneration, "fill-attention", "from-energy-generation-low"],
    [ThrsControlPcsMode.Off, "fill-brand", "from-energy-consumption-low"],
    [ThrsControlPcsMode.Sailing, "fill-brand", "from-energy-consumption-low"],
    [undefined, "fill-brand", "from-energy-consumption-low"],
  ])("colours a thruster in %s with a %s pod and a %s fill", (mode, podColour, fillColour) => {
    expect(pod(mode).classes()).toContain(podColour);
    expect(fill(mode).classes()).toContain(fillColour);
  });

  test("keeps the fill inside the disc's port and starboard edges", () => {
    const edges = fill(ThrsControlPcsMode.Propulsion).element.parentElement as HTMLElement;

    expect(parseFloat(edges.style.inset)).toBeCloseTo(3.72);
  });

  test.each([
    [ThrsControlPcsMode.Regeneration, "level-bar-sheen--charging"],
    [ThrsControlPcsMode.Propulsion, "level-bar-sheen--discharging"],
    [ThrsControlPcsMode.Maneuvering, "level-bar-sheen--discharging"],
  ])("slides a sheen over the fill of a thruster in %s: %s", (mode, direction) => {
    expect(mountDial(mode).get(".level-bar-sheen").classes()).toEqual(
      expect.arrayContaining([direction, "level-bar-sheen--subtle"]),
    );
  });

  test("slides the sheen once every two turns of the propeller", () => {
    const sheen = mountDial(ThrsControlPcsMode.Propulsion).get(".level-bar-sheen");

    expect((sheen.element as HTMLElement).style.animationDuration).toBe("3.4s");
  });

  test("slides no sheen over the fill of a thruster that is off", () => {
    expect(mountDial(ThrsControlPcsMode.Off).find(".level-bar-sheen").exists()).toBe(false);
  });

  test("fills from the bottom with the power as a share of the most it can reach", () => {
    expect((fill(ThrsControlPcsMode.Propulsion).element as HTMLElement).style.height).toBe("25%");
  });

  test("turns its propeller faster the more power the thruster has", () => {
    const propeller = mountDial(ThrsControlPcsMode.Propulsion).get(".thruster-dial-pod--spinning");

    expect((propeller.element as HTMLElement).style.animationDuration).toBe("0.85s");
  });

  test("keeps the propeller still while the thruster is off", () => {
    expect(mountDial(ThrsControlPcsMode.Off).find(".thruster-dial-pod--spinning").exists()).toBe(
      false,
    );
  });

  test("shows no pod or degree ring while the azimuth is unknown", () => {
    const dial = mountDial(ThrsControlPcsMode.Propulsion, placeholder());

    expect(dial.find("g[transform^=rotate]").exists()).toBe(false);
    expect(dial.find("span.relative > svg").exists()).toBe(false);
  });
});

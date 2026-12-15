import { describe, expect, it } from "vitest";
import { DomesticLightingGroups } from "../gql/graphql";
import { groupLights } from "./mappers";

const group = (name: string): DomesticLightingGroups => ({
  id: name,
  name,
  roomId: "owners-cabin",
});

describe("groupLights", () => {
  it("puts the room's own groups first, then each bathroom's, the main kinds first", () => {
    const names = [
      "Bathroom SB Main",
      "Sconces",
      "Bathroom PS Night",
      "Ambient",
      "Stairs To Cockpit",
      "Bathroom PS Main",
      "Main",
      "Bathroom PS Ambient",
      "Night",
    ];

    const [lights] = groupLights(names.map(group));

    expect(lights.controls.map((light) => light.name)).toEqual([
      "Main",
      "Ambient",
      "Night",
      "Sconces",
      "Stairs To Cockpit",
      "Bathroom PS Main",
      "Bathroom PS Ambient",
      "Bathroom PS Night",
      "Bathroom SB Main",
    ]);
  });
});

import i18n from "@/i18n";
import { BlindsGroup, LightGroup, Room, RoomGroup, ShipArea } from "@/modules/domestic/types";
import { compareByName, isDefined } from "../../common/lib/utils";
import { DomesticBlinds, DomesticLightingGroups } from "../gql/graphql";

export const createArea = (group: RoomGroup, name: string, allRooms: Room[]): ShipArea => {
  return {
    name,
    group,
    rooms: allRooms.filter((room) => room.group === group).sort(compareByName),
  };
};

export const groupBlindsByGroup = (blinds: DomesticBlinds[]): BlindsGroup[] =>
  Object.values(Object.groupBy(blinds ?? [], ({ name }) => (blinds.length > 2 ? name! : "blinds")))
    .filter(isDefined)
    .map<BlindsGroup>((blinds) => ({
      name: blinds[0].name!,
      controls: blinds.map((blind) => ({
        ...blind,
        value: Number(blind.level ?? 0),
        name: blind.id.includes("blind")
          ? i18n.global.t("labels.blinds")
          : i18n.global.t("labels.shears"),
      })),
    }));

// A room's own groups come first and its bathrooms' after; within each, the groups whose
// name ends in one of these kinds lead in this order, and the rest follow by name.
const LIGHT_KINDS = ["Main", "Ambient", "Night", "Sconces"];

const lightOrder = (name: string): [number, string, number] => {
  const words = name.split(" ");
  const kind = LIGHT_KINDS.indexOf(words[words.length - 1]);
  const isBathroom = words[0] === "Bathroom";
  return [
    isBathroom ? 1 : 0,
    isBathroom ? words.slice(0, -1).join(" ") : "",
    kind === -1 ? LIGHT_KINDS.length : kind,
  ];
};

const compareLights = (a: DomesticLightingGroups, b: DomesticLightingGroups) => {
  const [aBathroom, aPlace, aKind] = lightOrder(a.name ?? "");
  const [bBathroom, bPlace, bKind] = lightOrder(b.name ?? "");
  return (
    aBathroom - bBathroom || aPlace.localeCompare(bPlace) || aKind - bKind || compareByName(a, b)
  );
};

export const groupLights = (lights: DomesticLightingGroups[]): LightGroup[] => [
  {
    name: i18n.global.t("labels.lights"),
    controls: [...lights].sort(compareLights),
  },
];

export const boolToInt = (value: boolean): number => (value ? 1 : 0);

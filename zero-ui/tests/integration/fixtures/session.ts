import { PlaywrightTestArgs, TestFixture } from "@playwright/test";
import { Room } from "../../../src/modules/domestic/types";

export interface SessionFixture {
  setRoom(room: Room): Promise<void>;
}

export const createSessionFixture = (): [
  TestFixture<SessionFixture, PlaywrightTestArgs>,
  {
    scope: "test";
    auto: boolean;
  },
] => [
  async ({ page }, use) => {
    const setRoom = async (room: Room) => {
      await page.evaluate((room) => window.localStorage.setItem("currentRoomId", room.id), room);
    };

    await use({ setRoom });
  },
  {
    scope: "test",
    auto: true,
  },
];

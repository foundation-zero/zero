import allRooms from "../../../data/all-rooms";
import { expect, test as testBase } from "../../../mocks/playwright";
import { getAllRooms, getVersion } from "../../../mocks/queries";
import AirconditioningPage from "./page";

const dutchCabin = allRooms.rooms.find((room) => room.id === "dutch-cabin")!;

const test = testBase.extend<{ aircoPage: AirconditioningPage }>({
  aircoPage: [
    async ({ page, worker, subscriptions, auth }, use) => {
      worker.use(getAllRooms, getVersion);

      const aircoPage = new AirconditioningPage(page, subscriptions);
      await auth.asUser();

      aircoPage.setInsideTemperature(
        dutchCabin,
        dutchCabin.airConditioning?.actualTemperature ?? 20,
      );
      await expect(aircoPage.actualTemperature).toBeVisible();

      await page.screenshot({ path: "screenshots/air-conditioning.png" });
      await use(aircoPage);
    },
    { auto: true },
  ],
});

test.describe("Air conditioning", () => {
  test("shows the correct temperature", async ({ aircoPage }) => {
    const actualTemperature = 23.1;
    aircoPage.setInsideTemperature(dutchCabin, actualTemperature);

    await expect(aircoPage.actualTemperature).toHaveText("231 ° ");
  });

  test("shows the correct setpoint", async ({ aircoPage }) => {
    const temperatureSetpoint = 25.3;
    aircoPage.setTemperatureSetpoint(dutchCabin, temperatureSetpoint);

    await expect(aircoPage.temperatureSetpoint).toHaveText("253 ° ");
  });
});

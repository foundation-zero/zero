import { SubscriptionInterceptor } from "@foundation-zero/graphql-subscriptions-mock";
import { Locator, Page } from "@playwright/test";
import { Room } from "../../../../src/modules/domestic/types";
import { ZeroSubscriptions } from "../../../mocks/playwright";

export type LightControl = [slider: Locator, track: Locator, toggle: Locator, value: string | null];

export default class AirconditioningPage {
  public constructor(
    private readonly page: Page,
    private readonly subscriptions: SubscriptionInterceptor<ZeroSubscriptions>,
  ) {}

  private get subscribeToRooms() {
    return this.subscriptions.subscribe("SubscribeToRooms");
  }

  public setTemperatureSetpoint(room: Room, temperatureSetpoint: number): void {
    this.subscribeToRooms.dispatch({
      rooms: [
        {
          ...room,
          airConditioning: {
            ...room.airConditioning!,
            temperatureSetpoint,
          },
        },
      ],
    });
  }

  public setInsideTemperature(room: Room, temperature: number): void {
    this.subscribeToRooms.dispatch({
      rooms: [
        {
          ...room,
          airConditioning: {
            ...room.airConditioning!,
            actualTemperature: temperature,
          },
        },
      ],
    });
  }

  public get actualTemperature(): Locator {
    return this.page.locator("#actualTemperature");
  }

  public get temperatureSetpoint() {
    return this.page.getByTestId("temperatureSetpoint");
  }
}

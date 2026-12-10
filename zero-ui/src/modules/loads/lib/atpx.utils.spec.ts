import { mqttGraphqlClient } from "@/modules/thrapp/graphql/client";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useApparentWind } from "./atpx.utils";

vi.mock("@/modules/thrapp/graphql/client", () => ({
  mqttGraphqlClient: { query: vi.fn() },
  mqttGraphqlContext: {},
}));

const respond = (data: unknown) => ({ toPromise: () => Promise.resolve({ data }) }) as never;

const atpx = (awa: number | null, aws: number | null) => ({
  atpx: {
    processed: {
      appWindAngle: { atprocessor0: awa === null ? null : { value: awa } },
      appWindSpeedKts: { atprocessor0: aws === null ? null : { value: aws } },
    },
  },
});

describe("useApparentWind", () => {
  beforeEach(() => {
    vi.mocked(mqttGraphqlClient.query).mockReset();
  });

  it("knows nothing before the first refresh", () => {
    const wind = useApparentWind();

    expect(wind.awa.value).toBeUndefined();
    expect(wind.aws.value).toBeUndefined();
  });

  it("reads the angle and the speed on each refresh", async () => {
    const wind = useApparentWind();

    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(atpx(-95, 12)));
    await wind.refresh();
    expect(wind.awa.value).toBe(-95);
    expect(wind.aws.value).toBe(12);

    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(atpx(30, 8)));
    await wind.refresh();
    expect(wind.awa.value).toBe(30);
    expect(wind.aws.value).toBe(8);
  });

  it("skips a refresh while a read is still running", async () => {
    let answer: (value: unknown) => void = () => {};
    vi.mocked(mqttGraphqlClient.query).mockReturnValueOnce({
      toPromise: () => new Promise((resolve) => (answer = resolve)),
    } as never);
    const wind = useApparentWind();

    const running = wind.refresh();
    await wind.refresh();
    expect(vi.mocked(mqttGraphqlClient.query).mock.calls.length).toBe(1);

    answer({ data: atpx(-95, 12) });
    await running;
    expect(wind.awa.value).toBe(-95);
    expect(wind.aws.value).toBe(12);
  });

  it("keeps the last values when a read fails", async () => {
    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(atpx(-95, 12)));
    const wind = useApparentWind();
    await wind.refresh();

    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(undefined));
    await wind.refresh();
    expect(wind.awa.value).toBe(-95);
    expect(wind.aws.value).toBe(12);
  });

  it("knows no value that atpx stopped sending", async () => {
    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(atpx(null, 12)));
    const wind = useApparentWind();

    await wind.refresh();
    expect(wind.awa.value).toBeUndefined();
    expect(wind.aws.value).toBe(12);
  });
});

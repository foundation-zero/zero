import type { Alarm } from "../types";

export function isActive(alarm: Pick<Alarm, "active"> | null): boolean {
  return !!alarm?.active;
}

/** Active and not yet acknowledged; an unknown acknowledgement counts as not acknowledged. */
export function isUnacknowledged(alarm: Pick<Alarm, "active" | "acknowledged"> | null): boolean {
  return isActive(alarm) && !alarm?.acknowledged;
}

/** Calls of the returned function while `request` is still running are skipped. */
export function skipWhilePending(request: () => Promise<void>): () => Promise<void> {
  let pending = false;
  return async () => {
    if (pending) {
      return;
    }
    pending = true;
    try {
      await request();
    } finally {
      pending = false;
    }
  };
}

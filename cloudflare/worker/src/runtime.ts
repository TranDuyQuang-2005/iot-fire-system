import type { RuntimeState, Telemetry } from "./types";

const CRITICAL_STATES = new Set(["WARNING", "HIGH_RISK", "FIRE", "SUPPRESSING", "POST_FIRE"]);

export interface TelemetryDecision {
  becameOnline: boolean;
  stateTransition: boolean;
  persist: boolean;
  next: RuntimeState;
}

export function acceptsSource(previous: RuntimeState | null, incoming: Telemetry): boolean {
  const latest = previous?.latest;
  if (!latest?.bootId) return true;
  if (!incoming.bootId) return false;
  if (latest.bootId === incoming.bootId)
    return incoming.bootEpoch === latest.bootEpoch && incoming.sequence! > latest.sequence!;
  if (latest.bootEpoch !== undefined) return incoming.bootEpoch !== undefined && incoming.bootEpoch > latest.bootEpoch;
  if (incoming.bootEpoch !== undefined) return true;
  return !previous?.retiredBoots?.includes(incoming.bootId) && latest.bootStartedAtUnix !== undefined &&
    incoming.bootStartedAtUnix !== undefined && incoming.bootStartedAtUnix > latest.bootStartedAtUnix;
}

export function decideTelemetry(
  previous: RuntimeState | null,
  telemetry: Telemetry,
  nowMs: number,
  persistenceIntervalMs: number
): TelemetryDecision {
  const becameOnline = previous === null || !previous.online;
  const stateTransition = previous?.lastState !== null && previous?.lastState !== undefined && previous.lastState !== telemetry.state;
  const intervalElapsed = previous === null || nowMs - previous.lastPersistedAt >= persistenceIntervalMs;
  const persist = intervalElapsed || stateTransition || CRITICAL_STATES.has(telemetry.state);
  return {
    becameOnline,
    stateTransition,
    persist,
    next: {
      online: true,
      lastTelemetryAt: nowMs,
      lastPersistedAt: persist ? nowMs : (previous?.lastPersistedAt ?? 0),
      lastState: telemetry.state,
      latest: telemetry,
      retiredBoots: previous?.latest?.bootId && previous.latest.bootId !== telemetry.bootId
        ? [...(previous.retiredBoots ?? []), previous.latest.bootId].slice(-16)
        : (previous?.retiredBoots ?? [])
    }
  };
}

export function isOffline(state: RuntimeState, nowMs: number, timeoutMs: number): boolean {
  return state.online && nowMs - state.lastTelemetryAt >= timeoutMs;
}

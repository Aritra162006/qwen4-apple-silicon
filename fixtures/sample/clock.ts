// A generated test clock.
export const RATE = 24;
export function ticks(seconds: number) {
  return Math.round(seconds * RATE);
}
export function clamp(t: number) { return Math.max(0,t); }

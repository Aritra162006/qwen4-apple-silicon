// Generated 30 fps motion fixture. Screen y increases downwards.
export const cueSeconds = 1.18
export function center(frame) {
  const t = frame / 30
  const h = t < 1 ? 1 - t * t : 1.5 * (t - 1) - (t - 1) ** 2
  return { x: 32 + 4 * frame, y: Math.round(140 - 110 * h) }
}

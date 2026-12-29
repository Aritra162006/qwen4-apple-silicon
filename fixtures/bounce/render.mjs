import { writeFileSync } from 'node:fs'
import { center, cueSeconds } from './motion.mjs'

const frames = Buffer.alloc(320 * 180 * 60 * 3)
for (let n = 0; n < 60; n++) {
  const ball = center(n)
  for (let y = 0; y < 180; y++) {
    for (let x = 0; x < 320; x++) {
      const i = ((n * 180 + y) * 320 + x) * 3
      const d = Math.hypot(x - ball.x, y - ball.y)
      const shadow = Math.exp(-((x - ball.x) ** 2 / 420 + (y - 152) ** 2 / 8))
      const b = y < 152 ? y * .12 : 35 - shadow * 22
      frames[i] = d <= 12 ? 250 : 8 + b
      frames[i+1] = d <= 12 ? 167 - 3 * (y - ball.y) : 23 + b
      frames[i+2] = d <= 12 ? 55 : 40 + b
    }
  }
}
const pcm = Buffer.alloc(2 * 48000 * 2)
for (let n = 0; n < 4800; n++) {
  const t = n / 48000
  const value = 18000 * Math.sin(2 * Math.PI * 340 * t) * Math.exp(-70 * t)
  pcm.writeInt16LE(Math.round(value), 2 * (Math.round(cueSeconds * 48000) + n))
}
writeFileSync('preview.rgb',frames)
writeFileSync('preview.pcm',pcm)

import { ticks, RATE } from "./clock.ts";
export function elapsed(seconds: number) { return ticks(seconds) / RATE; }
export function label(seconds: number) { return String(ticks(seconds)); }
export class Timer {}

/**
 * The shapes the ribbon can take. Every shape answers one question: for a point `s` along the
 * ribbon (0 is the tail, 1 is the head), where is it, how is it turned and how wide is it?
 * Positions are in scene units: the screen is always 10 units tall, with 0,0 in the middle.
 */
export interface Point { x: number; y: number; z: number; twist: number; width: number }
export interface Box { x: number; y: number; w: number; h: number }
type Stop = [x: number, y: number, z: number, twist: number, width: number];

export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const mix = (a: number, b: number, k: number) => a + (b - a) * k;
export const ease = (k: number) => { const t = clamp(k); return t * t * t * (t * (t * 6 - 15) + 10); };

/** A smooth line through a few stops, with samples spread evenly along its length. */
function through(stops: Stop[]) {
  const at = (u: number): Stop => {
    const i = Math.min(stops.length - 2, Math.floor(u));
    const t = u - i;
    const p = [stops[Math.max(0, i - 1)], stops[i], stops[i + 1], stops[Math.min(stops.length - 1, i + 2)]];
    return [0, 1, 2, 3, 4].map((c) => 0.5 * (2 * p[1][c] + (p[2][c] - p[0][c]) * t + (2 * p[0][c] - 5 * p[1][c] + 4 * p[2][c] - p[3][c]) * t * t + (3 * p[1][c] - p[0][c] - 3 * p[2][c] + p[3][c]) * t ** 3)) as Stop;
  };
  const fine = Array.from({ length: 601 }, (_, i) => at((i / 600) * (stops.length - 1)));
  const run = [0];
  for (let i = 1; i < fine.length; i++) run.push(run[i - 1] + Math.hypot(fine[i][0] - fine[i - 1][0], fine[i][1] - fine[i - 1][1]));
  const table = Array.from({ length: 401 }, (_, i) => {
    const want = (i / 400) * run[600];
    const j = Math.max(1, run.findIndex((r) => r >= want));
    const k = (want - run[j - 1]) / (run[j] - run[j - 1] || 1);
    return fine[j].map((v, c) => mix(fine[j - 1][c], v, k)) as Stop;
  });
  return (s: number, out: Point) => {
    const f = clamp(s) * 400;
    const i = Math.min(399, Math.floor(f));
    const [a, b, k] = [table[i], table[i + 1], f - i];
    out.x = mix(a[0], b[0], k); out.y = mix(a[1], b[1], k); out.z = mix(a[2], b[2], k); out.twist = mix(a[3], b[3], k); out.width = mix(a[4], b[4], k);
  };
}

// Measured from the middle of the band in brand/logo-main.svg, where the artwork is 510 wide.
const logoStops: Stop[] = ([
  [866, 526, -50, 0.7, 16], [866, 445, -48, 0.6, 46], [832, 383, -42, 0.45, 78], [737, 348, -30, 0.2, 98], [645, 374, -10, -0.25, 104],
  [598, 436, 8, -0.7, 108], [594, 500, 22, -0.95, 108], [620, 560, 34, -0.75, 98], [672, 604, 44, -0.3, 80], [738, 617, 52, 0.05, 78],
  [806, 613, 56, 0.25, 82], [866, 586, 58, 0.3, 86], [908, 538, 58, 0.22, 88], [936, 486, 56, 0.1, 88],
] as Stop[]).map(([x, y, z, t, w]) => [(x - 770) / 510, (478 - y) / 510, z / 300, t, w / 510]);
const logoLine = through(logoStops);
export const LOGO_STAR = { x: (955 - 770) / 510, y: (478 - 373) / 510, z: 0.12, size: 70 / 510 };

const askLine = through([
  [-0.33, 0.2, -0.1, 0.3, 0.12], [-0.25, 0.4, -0.05, 0.1, 0.15], [0, 0.5, 0, -0.1, 0.165], [0.26, 0.39, 0.05, -0.3, 0.165], [0.28, 0.15, 0.08, -0.2, 0.16],
  [0.12, -0.03, 0.06, 0, 0.155], [0.01, -0.17, 0.02, 0.15, 0.15], [0, -0.32, 0, 0.2, 0.14],
]);
export const ASK_STAR = { x: 0, y: -0.53, z: 0, size: 0.115 };

/** Places a flat-drawn shape inside a box on the page, turned by `yaw` and `pitch`. */
function placed(line: (s: number, out: Point) => void) {
  return (s: number, box: Box, size: number, yaw: number, pitch: number, out: Point) => {
    line(s, out);
    turn(out, yaw, pitch);
    out.x = box.x + out.x * size; out.y = box.y + out.y * size; out.z *= size; out.width *= size;
  };
}
export function turn(p: { x: number; y: number; z: number }, yaw: number, pitch: number) {
  const x = p.x * Math.cos(yaw) + p.z * Math.sin(yaw);
  const z = p.z * Math.cos(yaw) - p.x * Math.sin(yaw);
  p.x = x;
  p.z = z * Math.cos(pitch) + p.y * Math.sin(pitch);
  p.y = p.y * Math.cos(pitch) - z * Math.sin(pitch);
}
export const logo = placed(logoLine);
export const ask = placed(askLine);

/** The caller's voice: a long wave across the screen that passes behind the call card. */
export function wave(s: number, box: Box, screen: number, time: number, loud: number, out: Point) {
  const x = mix(-screen * 0.62, screen * 0.62, s);
  const near = Math.exp(-(((x - box.x) / (box.w * 0.72)) ** 2));
  const swell = Math.sin(s * 7.5 - time * 0.55) * 0.32 + Math.sin(s * 13 + time * 0.4) * 0.12;
  const sound = Math.sin(s * 34 - time * 7.5) * 0.5 + Math.sin(s * 21 - time * 5.2) * 0.5;
  out.x = x;
  out.y = mix(-3.5, box.y - box.h * 0.12, near) + swell * 1.2 + sound * loud * mix(0.55, 1.15, near);
  out.z = Math.cos(s * 9 - time * 0.5) * 0.7 - 0.5;
  out.twist = Math.sin(s * 8 - time * 0.6) * 0.85 + sound * loud * 0.5;
  out.width = 0.78 + 0.16 * Math.sin(s * 11 + time * 0.3);
}

/** Weaves down the page behind each example, always a little ahead of the reader. */
export function trail(s: number, stops: { x: number; top: number; bottom: number }[], time: number, page: number, out: Point) {
  const y = mix(6.2, -2.6, s);
  let x = stops[0].x;
  for (let i = 1; i < stops.length; i++) x = mix(x, stops[i].x, ease((stops[i - 1].bottom - y) / Math.max(0.4, stops[i - 1].bottom - stops[i].top)));
  const drift = y - page;
  out.x = x + Math.sin(drift * 0.8 + time * 0.25) * 0.3;
  out.y = y;
  out.z = -0.9 + Math.sin(drift * 0.7) * 0.6;
  out.twist = Math.sin(drift * 0.55 + time * 0.2) * 0.9;
  out.width = 0.92;
}

/** Runs up to the safety gate. `through` is 0 while it is held back and 1 once it may pass. */
export function gated(s: number, box: Box, ring: number, screen: number, time: number, passed: number, out: Point) {
  const from = -screen * 0.6;
  const held = box.x + box.w * 0.1 - ring * 0.55 - 1.05;
  const head = mix(held, box.x + box.w * 0.75, passed);
  out.x = mix(from, head, s);
  const near = clamp((s - 0.55) / 0.45);
  const calm = 1 - ease(near) * 0.8;
  out.y = box.y + Math.sin(s * 8 - time * 0.7) * 0.42 * calm - (1 - passed) * near ** 3 * 0.45;
  out.z = Math.cos(s * 6 - time * 0.5) * 0.35 * calm;
  out.twist = Math.sin(s * 7 - time * 0.6) * 0.8 * calm + 0.25;
  out.width = Math.min(0.72, box.h * 0.2);
}

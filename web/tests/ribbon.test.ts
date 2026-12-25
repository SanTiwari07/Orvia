import { describe, expect, it } from 'vitest';
import { ask, gated, logo, makeBend, readBend, trail, unroll, wave, type Bend, type Point } from '../src/landing/ribbon/shapes';
import { makeSharpness } from '../src/landing/ribbon/sharpness';
import { TURNS } from '../src/landing/ribbon/turns';

const N = 301;
const at = (i: number) => i / (N - 1);
const wide = 16;
const box = { x: 3, y: 0, w: 6, h: 6 };
const empty = (): Point => ({ x: 0, y: 0, z: 0, twist: 0, width: 0 });
const draw = (shape: (s: number, out: Point) => void) => Array.from({ length: N }, (_, i) => { const p = empty(); shape(at(i), p); return p; });
const length = (line: Point[]) => line.slice(1).reduce((n, p, i) => n + Math.hypot(p.x - line[i].x, p.y - line[i].y), 0);
const read = (line: Point[], from: number): Bend => { const b = makeBend(N); readBend(line, from, b); return b; };

const kinds: ((s: number, out: Point, time: number) => void)[] = [
  (s, p) => logo(s, box, 6, 0.1, 0.1, p),
  (s, p, time) => wave(s, box, wide, time, 0.6, p),
  (s, p, time) => trail(s, [{ x: 4, top: 4, bottom: 1 }, { x: -4, top: -1, bottom: -4 }], time, 20, p),
  (s, p, time) => gated(s, { x: -4, y: -1, w: 6, h: 3 }, 1.2, wide, time, 0, p),
  (s, p) => ask(s, { x: -4, y: 0, w: 4, h: 4 }, 3.6, 0.2, 0.1, p),
  (s, p) => logo(s, box, 5, 0.2, 0.1, p),
];
const shape = (i: number, time: number) => draw((s, p) => kinds[i](s, p, time));
const shapes = (time: number) => kinds.map((_, i) => shape(i, time));

describe('the ribbon between two shapes', () => {
  it('starts exactly as one shape and ends exactly as the next', () => {
    const all = shapes(3);
    TURNS.forEach(([from, to], i) => {
      const [a, b] = [read(all[i], from), read(all[i + 1], to)];
      for (const [k, line] of [[0, all[i]], [1, all[i + 1]]] as const) {
        const out = Array.from({ length: N }, empty);
        unroll(a, b, new Float32Array(N).fill(k), k, out);
        expect(Math.max(...out.map((p, j) => Math.hypot(p.x - line[j].x, p.y - line[j].y)))).toBeLessThan(0.01);
      }
    });
  });

  it('never pinches or balloons: its length stays between the lengths of the two shapes', () => {
    const all = shapes(3);
    TURNS.forEach(([from, to], i) => {
      const [a, b] = [read(all[i], from), read(all[i + 1], to)];
      const [short, long] = [length(all[i]), length(all[i + 1])].sort((x, y) => x - y);
      for (let k = 0; k <= 1; k += 0.05) {
        const out = Array.from({ length: N }, empty);
        unroll(a, b, new Float32Array(N).fill(k), k, out);
        expect(length(out)).toBeGreaterThan(short * 0.98);
        expect(length(out)).toBeLessThan(long * 1.02);
      }
    });
  });

  it('never flips from one frame to the next while the shapes themselves move', () => {
    const half = new Float32Array(N).fill(0.5);
    const frame = (time: number, i: number) => {
      const out = Array.from({ length: N }, empty);
      unroll(read(shape(i, time), TURNS[i][0]), read(shape(i + 1, time), TURNS[i][1]), half, 0.5, out);
      return out;
    };
    TURNS.forEach((_, i) => {
      let before = frame(0, i);
      for (let time = 1 / 60; time < 8; time += 1 / 30) {
        const now = frame(time, i);
        const most = Math.max(...now.map((p, j) => Math.hypot(p.x - before[j].x, p.y - before[j].y)));
        expect(most).toBeLessThan(0.7);
        before = now;
      }
    });
  });
});

describe('how sharply the ribbon is drawn', () => {
  it('stays sharp in Low Power Mode, where Safari never goes above 30 frames a second', () => {
    const s = makeSharpness(1.5);
    for (let second = 0; second < 60; second++) s.judge(1 / 30);
    expect(s.ratio).toBe(1.5);
  });
  it('gives a slow computer fewer pixels, for as long as that helps', () => {
    const s = makeSharpness(2);
    for (let second = 0; second < 20; second++) s.judge(0.012 * s.ratio ** 2 + 0.004);
    expect(s.ratio).toBeLessThan(1.7);
    expect(s.ratio).toBeGreaterThanOrEqual(1.25);
  });
  it('is never made coarse, not even on a very slow computer', () => {
    const s = makeSharpness(2);
    for (let second = 0; second < 60; second++) s.judge(0.05 * s.ratio ** 2);
    expect(s.ratio).toBeGreaterThanOrEqual(1.25);
    const plain = makeSharpness(1);
    for (let second = 0; second < 60; second++) plain.judge(0.05);
    expect(plain.ratio).toBe(1);
  });
  it('gets sharp again after a short busy moment', () => {
    const s = makeSharpness(2);
    s.judge(0.04); s.judge(0.03);
    expect(s.ratio).toBeLessThan(2);
    for (let second = 0; second < 10; second++) s.judge(1 / 60);
    expect(s.ratio).toBe(2);
  });
  it('does not keep changing on a computer that can only just manage', () => {
    const s = makeSharpness(2);
    let changes = 0;
    for (let second = 0; second < 300; second++) if (s.judge(0.0065 * s.ratio ** 2 + 0.002)) changes++;
    expect(changes).toBeLessThan(12);
  });
  it('leaves a fast computer alone', () => {
    const s = makeSharpness(1.5);
    for (let second = 0; second < 20; second++) expect(s.judge(1 / 60)).toBe(false);
    expect(s.ratio).toBe(1.5);
  });
});

import { useEffect, useRef } from 'react';

export interface Point { x: number; y: number }

const path = (a: Point, b: Point, sag: number) => {
  const dx = b.x - a.x;
  return `M${a.x} ${a.y} C ${a.x + dx * 0.32} ${a.y + sag}, ${b.x - dx * 0.32} ${b.y + sag}, ${b.x} ${b.y}`;
};
const restSag = (a: Point, b: Point) => 20 + Math.abs(b.x - a.x) * 0.095;

/** A patch cord. The free end follows the pointer exactly while held, and settles with a spring when released. */
export function Cord({ from, to, color, held, dashed, faded }: { from: Point; to: Point; color: string; held?: boolean; dashed?: boolean; faded?: boolean }) {
  const lines = useRef<(SVGPathElement | null)[]>([]);
  const plug = useRef<SVGGElement>(null);
  const cur = useRef({ x: to.x, y: to.y, s: restSag(from, to), vx: 0, vy: 0, vs: 0 });
  const frame = useRef(0);

  useEffect(() => {
    const c = cur.current;
    const draw = () => {
      const d = path(from, c, c.s);
      lines.current.forEach((l) => l?.setAttribute('d', d));
      plug.current?.setAttribute('transform', `translate(${c.x} ${c.y})`);
    };
    cancelAnimationFrame(frame.current);
    const target = { x: to.x, y: to.y, s: restSag(from, to) };
    if (held || matchMedia('(prefers-reduced-motion: reduce)').matches) {
      Object.assign(c, target, { vx: 0, vy: 0, vs: 0 });
      draw();
      return;
    }
    let prev = performance.now();
    const step = (now: number) => {
      const dt = Math.min(0.032, (now - prev) / 1000);
      prev = now;
      for (const [p, v, k, z] of [['x', 'vx', 420, 36], ['y', 'vy', 420, 36], ['s', 'vs', 260, 14]] as const) {
        c[v] += (k * (target[p] - c[p]) - z * c[v]) * dt;
        c[p] += c[v] * dt;
      }
      const still = Math.abs(target.x - c.x) + Math.abs(target.y - c.y) + Math.abs(target.s - c.s) < 0.3 && Math.abs(c.vx) + Math.abs(c.vy) + Math.abs(c.vs) < 3;
      if (still) Object.assign(c, target);
      draw();
      if (!still) frame.current = requestAnimationFrame(step);
    };
    draw();
    frame.current = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame.current);
  }, [from.x, from.y, to.x, to.y, held]);

  const common = { fill: 'none', strokeLinecap: 'round' as const };
  return (
    <g style={{ opacity: faded ? 0.28 : 1, transition: 'opacity 160ms ease' }}>
      <path ref={(e) => { lines.current[0] = e; }} {...common} stroke="oklch(0.12 0.03 215 / 0.45)" strokeWidth={8} transform="translate(0 4)" />
      <path ref={(e) => { lines.current[1] = e; }} {...common} stroke={color} strokeWidth={5} strokeDasharray={dashed ? '1 10' : undefined} />
      <circle cx={from.x} cy={from.y} r={6.5} fill={color} />
      <g ref={plug}><circle r={8.5} fill={color} /><circle r={3} fill="var(--panel)" /></g>
    </g>
  );
}

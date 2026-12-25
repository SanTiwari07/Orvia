import { useEffect, useRef } from 'react';
import { cx } from './kit';

const SETTLE_MS = 340;
const AGENT = ['#5535e8', '#7a5af8', '#4d8dff'];
const CALLER = ['#4d8dff', '#4d8dff', '#4d8dff'];

/**
 * Bars that follow a sound. `read` gives the height of a bar from 0 to 1, so the same component
 * can show the scripted demo now and real call audio later. It only redraws while `active`, and for
 * a third of a second after that, so the bars settle instead of dropping flat. `caller` makes the
 * bars blue, to tell the two voices apart.
 */
export function Waveform({ read, active, caller = false, bars = 45, className }: { read: (bar: number, bars: number) => number; active: boolean; caller?: boolean; bars?: number; className?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const latest = useRef(read);
  latest.current = read;
  const shown = useRef<number[]>([]);

  useEffect(() => {
    const canvas = ref.current!;
    const ctx = canvas.getContext('2d')!;
    let frame = 0;
    let width = 0;
    let height = 0;
    let fill: CanvasGradient | string = '#7a5af8';
    let settled = 1;
    const draw = () => {
      ctx.clearRect(0, 0, width, height);
      ctx.fillStyle = fill;
      const gap = width / bars;
      const thick = Math.min(4, gap * 0.52);
      for (let i = 0; i < bars; i++) {
        const target = latest.current(i, bars);
        const now = settled < 1 ? target + ((shown.current[i] ?? target) - target) * (1 - settled) ** 3 : target;
        if (active) shown.current[i] = now;
        const h = Math.max(thick, now * height);
        ctx.beginPath();
        ctx.roundRect(i * gap + (gap - thick) / 2, (height - h) / 2, thick, h, thick / 2);
        ctx.fill();
      }
    };
    const resize = () => {
      const scale = Math.min(devicePixelRatio, 2);
      width = canvas.clientWidth;
      height = canvas.clientHeight;
      canvas.width = width * scale;
      canvas.height = height * scale;
      ctx.setTransform(scale, 0, 0, scale, 0, 0);
      const g = ctx.createLinearGradient(0, 0, width, 0);
      const [from, middle, to] = caller ? CALLER : AGENT;
      g.addColorStop(0, from);
      g.addColorStop(0.6, middle);
      g.addColorStop(1, to);
      fill = g;
      draw();
    };
    const loop = () => { draw(); frame = requestAnimationFrame(loop); };
    const sizes = new ResizeObserver(resize);
    sizes.observe(canvas);
    const settles = !active && shown.current.length > 0 && !matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (settles) settled = 0;
    resize();
    if (active) loop();
    else if (settles) {
      let from = 0;
      frame = requestAnimationFrame(function settle(at) {
        from ||= at;
        settled = Math.min(1, (at - from) / SETTLE_MS);
        draw();
        if (settled < 1) frame = requestAnimationFrame(settle); else shown.current = [];
      });
    }
    return () => { cancelAnimationFrame(frame); sizes.disconnect(); };
  }, [active, bars, caller]);

  return <canvas ref={ref} aria-hidden className={cx('block w-full', className)} />;
}

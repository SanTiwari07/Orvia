import { useEffect, useRef } from 'react';
import { cx } from './kit';

/**
 * Bars that follow a sound. `read` gives the height of a bar from 0 to 1, so the same component
 * can show the scripted demo now and real call audio later. It only redraws while `active`.
 */
export function Waveform({ read, active, bars = 45, className }: { read: (bar: number, bars: number) => number; active: boolean; bars?: number; className?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const latest = useRef(read);
  latest.current = read;

  useEffect(() => {
    const canvas = ref.current!;
    const ctx = canvas.getContext('2d')!;
    let frame = 0;
    let width = 0;
    let height = 0;
    let fill: CanvasGradient | string = '#7a5af8';
    const draw = () => {
      ctx.clearRect(0, 0, width, height);
      ctx.fillStyle = fill;
      const gap = width / bars;
      const thick = Math.min(4, gap * 0.52);
      for (let i = 0; i < bars; i++) {
        const h = Math.max(thick, latest.current(i, bars) * height);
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
      g.addColorStop(0, '#5535e8');
      g.addColorStop(0.6, '#7a5af8');
      g.addColorStop(1, '#4d8dff');
      fill = g;
      draw();
    };
    const loop = () => { draw(); frame = requestAnimationFrame(loop); };
    const sizes = new ResizeObserver(resize);
    sizes.observe(canvas);
    resize();
    if (active) loop();
    return () => { cancelAnimationFrame(frame); sizes.disconnect(); };
  }, [active, bars]);

  return <canvas ref={ref} aria-hidden className={cx('block w-full', className)} />;
}

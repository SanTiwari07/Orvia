import { useEffect, useRef, useState } from 'react';
import { cx } from '@/ui/kit';

function can3D() { try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } }

/**
 * The 3D layer behind the page. It loads after the words, so it never delays them. People who ask
 * for less motion, and browsers without WebGL, keep the still picture in the hero instead.
 */
export function RibbonCanvas() {
  const ref = useRef<HTMLCanvasElement>(null);
  const [state, setState] = useState<'waiting' | 'on' | 'off'>('waiting');
  useEffect(() => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches || !can3D()) { setState('off'); return; }
    let gone = false;
    let stop = () => {};
    import('./scene').then(({ startRibbon }) => {
      if (gone) return;
      stop = startRibbon(ref.current!, () => setState('on'), () => setState('off')).stop;
    }).catch(() => { if (!gone) setState('off'); });
    return () => { gone = true; stop(); };
  }, []);
  useEffect(() => { document.documentElement.dataset.ribbon3d = state; return () => { delete document.documentElement.dataset.ribbon3d; }; }, [state]);
  return <canvas ref={ref} aria-hidden className={cx('ribbon-canvas', state === 'on' && 'ribbon-canvas-on')} />;
}

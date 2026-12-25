import { useCallback, useEffect, useRef, useState, type RefObject } from 'react';
import { clock, demoAt, duration, level } from './demoCall';

const START_AFTER_INTRO_MS = 1300;
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const snapshot = (t: number) => ({ ...demoAt(t), clock: clock(t) });

/** Runs the scripted call. The clock lives in a ref, and React only re-renders when something visible changes. */
export function useDemoCall(card: RefObject<HTMLElement | null>) {
  const time = useRef(0);
  const [now, setNow] = useState(() => { if (calm()) time.current = duration; return snapshot(time.current); });
  const [playing, setPlaying] = useState(false);
  const [onScreen, setOnScreen] = useState(false);

  const seek = useCallback((t: number) => {
    time.current = t;
    const next = snapshot(t);
    setNow((old) => (old.text === next.text && old.clock === next.clock && old.phase === next.phase && old.speaker === next.speaker && old.booking === next.booking ? old : next));
  }, []);

  useEffect(() => {
    if (calm()) return;
    const id = setTimeout(() => setPlaying(time.current < duration), START_AFTER_INTRO_MS); // not after someone skipped to the end
    return () => clearTimeout(id);
  }, []);

  useEffect(() => {
    const seen = new IntersectionObserver(([e]) => setOnScreen(e.isIntersecting), { threshold: 0.2 });
    seen.observe(card.current!);
    return () => seen.disconnect();
  }, [card]);

  // Off screen, the call waits where it is instead of finishing unseen.
  const running = playing && onScreen;
  useEffect(() => {
    if (!running) return;
    let last = performance.now();
    let frame = requestAnimationFrame(function tick(at) {
      seek(Math.min(duration, time.current + Math.min(0.5, Math.max(0, at - last) / 1000)));
      last = at;
      if (time.current >= duration) setPlaying(false);
      else frame = requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(frame);
  }, [running, seek]);

  return {
    now,
    playing,
    running,
    level: useCallback((bar: number, bars: number) => level(time.current, bar, bars), []),
    play: () => { if (time.current >= duration) seek(0); setPlaying(true); },
    pause: () => setPlaying(false),
    replay: () => { seek(0); setPlaying(true); },
    skip: () => { seek(duration); setPlaying(false); },
  };
}

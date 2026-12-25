import { LazyMotion, MotionConfig, type Transition } from 'motion/react';
import * as m from 'motion/react-m';
import { useSyncExternalStore, type ReactNode } from 'react';

// The curves from docs/design/motion.md, the same ones as in index.css. Lengths are in seconds, as Motion wants them.
export const enter: Transition = { duration: 0.24, ease: [0.16, 1, 0.3, 1] };
export const standard: Transition = { duration: 0.24, ease: [0.2, 0.7, 0.2, 1] };
export const leave: Transition = { duration: 0.14, ease: [0.4, 0, 1, 1] };

const less = matchMedia('(prefers-reduced-motion: reduce)');
const watch = (tell: () => void) => { less.addEventListener('change', tell); return () => less.removeEventListener('change', tell); };
/** True for people who ask for less motion. It follows the setting while the page is open. */
export const useCalm = () => useSyncExternalStore(watch, () => less.matches);

// Motion's engine comes in its own file, so the first page stays light. If it never arrives, nothing may stay
// hidden waiting for it, so index.css then shows everything as it ends up.
const engine = () => import('./features').then((f) => f.default, () => { document.documentElement.dataset.still = ''; return new Promise<never>(() => {}); });

/** Goes around the whole site. With less motion, everything is in its finished state straight away. */
export function MotionRoot({ children }: { children: ReactNode }) {
  return <LazyMotion features={engine} strict><MotionConfig skipAnimations={useCalm()} transition={enter}>{children}</MotionConfig></LazyMotion>;
}

/** Content that has just loaded, or has just taken the place of something else. */
export const Arrive = ({ rise = 0, className, children }: { rise?: number; className?: string; children: ReactNode }) => (
  <m.div initial={{ opacity: 0, y: rise }} animate={{ opacity: 1, y: 0 }} className={className}>{children}</m.div>
);

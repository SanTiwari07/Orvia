import { useEffect, useId, useState } from 'react';
import mainSvg from '../../../brand/logo-main.svg?raw';
import { brand } from '@/brand';
import { cx } from './kit';

// The intro draws the supplied artwork itself: its own shapes, uncovered by a moving stroke.
const defs = mainSvg.match(/<defs>.*?<\/defs>/s)?.[0] ?? '';
const shapes = mainSvg.match(/<path\b[^>]*\/>/g) ?? [];
const box = mainSvg.match(/viewBox="([^"]+)"/)?.[1] ?? '0 0 510 510';
const LOOP = 'M868 535C868 424 812 347 736 347C652 347 594 402 588 484C586 540 622 588 690 625';
const TAIL = 'M630 613L748 613L812 613C880 613 920 566 940 455';

const SEEN = 'intro-seen';
const INTRO_MS = 1150;
const storage = () => { try { return window.sessionStorage; } catch { return null; } };
/** True once per visit, and never for people who ask for less motion. Decided before the first paint. */
const firstTime = () => !storage()?.getItem(SEEN) && !matchMedia('(prefers-reduced-motion: reduce)').matches;

export function Symbol({ size, intro = false, className }: { size: number; intro?: boolean; className?: string }) {
  const mask = `draw${useId().replace(/\W/g, '')}`;
  const [drawing, setDrawing] = useState(intro);
  useEffect(() => {
    if (!drawing) return;
    storage()?.setItem(SEEN, '1');
    const id = setTimeout(() => setDrawing(false), INTRO_MS);
    return () => clearTimeout(id);
  }, [drawing]);
  if (!drawing) return <img src={brand.logo.main} width={size} height={size} alt="" className={cx('shrink-0', className)} />;
  const part = (name: string, line: string, art: string[]) =>
    `<mask id="${mask}${name}" maskUnits="userSpaceOnUse" x="530" y="222" width="510" height="510"><path class="logo-ribbon logo-${name}" pathLength="1" d="${line}"/></mask><g mask="url(#${mask}${name})">${art.join('')}</g>`;
  const html = `${defs}${part('loop', LOOP, shapes.slice(0, 2))}${part('tail', TAIL, shapes.slice(2, 3))}<g class="logo-star">${shapes[3]}</g>`;
  return <svg width={size} height={size} viewBox={box} aria-hidden className={cx('shrink-0', className)} dangerouslySetInnerHTML={{ __html: html }} />;
}

export function Logo({ onDark = false, intro = false, size = 40 }: { onDark?: boolean; intro?: boolean; size?: number }) {
  const [draws] = useState(() => intro && firstTime());
  return (
    <span className={cx('inline-flex items-center gap-2 font-bold tracking-[-0.03em]', onDark ? 'text-white' : 'text-ink')} style={{ fontSize: size * 0.6 }}>
      {onDark ? <img src={brand.logo.onDark} width={size} height={size} alt="" /> : <Symbol size={size} intro={draws} />}
      <span className={draws ? 'logo-word' : undefined}>{brand.name}</span>
    </span>
  );
}

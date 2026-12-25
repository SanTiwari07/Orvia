import { useLayoutEffect } from 'react';

/**
 * Lets elements marked `data-reveal` arrive once, as the reader reaches them. Nothing is hidden
 * until this has run, so the page is complete without it, and for people who ask for less motion.
 */
export function useReveal() {
  useLayoutEffect(() => {
    if (!matchMedia('(prefers-reduced-motion: no-preference)').matches) return;
    const page = document.documentElement;
    const waiting = [...document.querySelectorAll<HTMLElement>('[data-reveal]')].filter((e) => { const seen = e.getBoundingClientRect().top < innerHeight; if (seen) e.dataset.seen = 'already'; return !seen; });
    // The tall margin counts everything above the screen as reached, so a jump past a section still marks it.
    const seen = new IntersectionObserver((es) => es.forEach((e) => {
      if (!e.isIntersecting) return;
      // Someone who jumps down the page finds everything above already in place.
      (e.target as HTMLElement).dataset.seen = e.boundingClientRect.bottom < 0 ? 'already' : '';
      seen.unobserve(e.target);
    }), { rootMargin: '1000000px 0px -14% 0px' });
    waiting.forEach((e) => seen.observe(e));
    page.dataset.reveal = '';
    return () => { seen.disconnect(); delete page.dataset.reveal; };
  }, []);
}

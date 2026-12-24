import { Tooltip } from 'radix-ui';
import { lazy, Suspense, useEffect } from 'react';
import { Route, Routes, useLocation } from 'react-router';
import { Landing } from '@/landing/Landing';
import { NotFound } from '@/screens/NotFound';

// A page for reviewing colours and components. It is left out of the built site.
const DesignSystem = import.meta.env.DEV ? lazy(() => import('@/dev/DesignSystem')) : null;

function ScrollReset() {
  const { pathname } = useLocation();
  useEffect(() => { if (!location.hash) window.scrollTo(0, 0); }, [pathname]);
  return null;
}

export function App() {
  return (
    <Tooltip.Provider delayDuration={350} skipDelayDuration={400}>
      <ScrollReset />
      <Routes>
        <Route path="/" element={<Landing />} />
        {DesignSystem && <Route path="/design" element={<Suspense fallback={null}><DesignSystem /></Suspense>} />}
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Tooltip.Provider>
  );
}

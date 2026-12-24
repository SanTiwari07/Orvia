import { Tooltip } from 'radix-ui';
import { lazy, Suspense, useEffect } from 'react';
import { Route, Routes, useLocation } from 'react-router';
import { NotFound } from '@/screens/NotFound';

const Workspace = lazy(() => import('./Workspace'));
const Landing = lazy(() => import('@/screens/Landing'));

function ScrollReset() {
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo(0, 0); }, [pathname]);
  return null;
}

export function App() {
  return (
    <Tooltip.Provider delayDuration={350} skipDelayDuration={400}>
      <ScrollReset />
      <Suspense fallback={<div className="min-h-dvh bg-panel" />}>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/app/*" element={<Suspense fallback={<div className="min-h-dvh" />}><Workspace /></Suspense>} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </Tooltip.Provider>
  );
}

import { Tooltip } from 'radix-ui';
import { lazy, Suspense, useEffect } from 'react';
import { Route, Routes, useLocation } from 'react-router';
import { Landing } from '@/landing/Landing';
import { NotFound } from '@/screens/NotFound';

// Loaded only when opened, so the landing page stays small.
const SignIn = lazy(() => import('@/SignIn'));
const Settings = lazy(() => import('@/owner/Settings'));
const System = lazy(() => import('@/admin/System'));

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
      <Suspense fallback={null}>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/sign-in" element={<SignIn key="owner" area="owner" />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/admin/sign-in" element={<SignIn key="admin" area="admin" />} />
          <Route path="/admin" element={<System />} />
          {DesignSystem && <Route path="/design" element={<DesignSystem />} />}
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </Tooltip.Provider>
  );
}

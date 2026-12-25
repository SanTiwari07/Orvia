import { Tooltip } from 'radix-ui';
import { lazy, Suspense, useEffect } from 'react';
import { Route, Routes, useLocation } from 'react-router';
import { Landing } from '@/landing/Landing';
import { NotFound } from '@/screens/NotFound';
import { MotionRoot } from '@/ui/motion';

// Loaded only when opened, so the landing page stays small.
const SignIn = lazy(() => import('@/SignIn'));
const Demo = lazy(() => import('@/call/Demo'));
const Agents = lazy(() => import('@/owner/Agents'));
const Settings = lazy(() => import('@/owner/Settings'));
const Report = lazy(() => import('@/screens/Report'));
const AdminLayout = lazy(() => import('@/admin/AdminLayout'));
const System = lazy(() => import('@/admin/System'));
const Businesses = lazy(() => import('@/admin/Businesses'));
const Reports = lazy(() => import('@/admin/Reports'));
const History = lazy(() => import('@/admin/History'));

// A page for reviewing colours and components. It is left out of the built site.
const DesignSystem = import.meta.env.DEV ? lazy(() => import('@/dev/DesignSystem')) : null;

function ScrollReset() {
  const { pathname } = useLocation();
  useEffect(() => { if (!location.hash) window.scrollTo(0, 0); }, [pathname]);
  return null;
}

export function App() {
  return (
    <MotionRoot><Tooltip.Provider delayDuration={350} skipDelayDuration={400}>
      <ScrollReset />
      <Suspense fallback={null}>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/report" element={<Report />} />
          <Route path="/demo" element={<Demo />} />
          <Route path="/sign-in" element={<SignIn key="owner" area="owner" />} />
          <Route path="/agents" element={<Agents />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/admin/sign-in" element={<SignIn key="admin" area="admin" />} />
          <Route path="/admin" element={<AdminLayout />}>
            <Route index element={<System />} />
            <Route path="businesses" element={<Businesses />} />
            <Route path="reports" element={<Reports />} />
            <Route path="history" element={<History />} />
          </Route>
          {DesignSystem && <Route path="/design" element={<DesignSystem />} />}
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </Tooltip.Provider></MotionRoot>
  );
}

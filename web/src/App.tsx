import { Tooltip } from 'radix-ui';
import { lazy, Suspense, useEffect } from 'react';
import { Route, Routes, useLocation } from 'react-router';
import { Landing } from '@/landing/Landing';
import { NotFound } from '@/screens/NotFound';
import { MotionRoot } from '@/ui/motion';

// Loaded only when opened, so the landing page stays small.
const SignIn = lazy(() => import('@/SignIn'));
const Demo = lazy(() => import('@/call/Demo'));
const Home = lazy(() => import('@/owner/Home'));
const Calls = lazy(() => import('@/owner/Calls'));
const CallPage = lazy(() => import('@/owner/Calls').then((m) => ({ default: m.CallPage })));
const Numbers = lazy(() => import('@/owner/Numbers'));
const Usage = lazy(() => import('@/owner/Usage'));
const Agents = lazy(() => import('@/owner/Agents'));
const NewAgent = lazy(() => import('@/owner/hire/Hire').then((m) => ({ default: m.NewAgent })));
const Setup = lazy(() => import('@/owner/hire/Hire').then((m) => ({ default: m.Setup })));
const AgentPage = lazy(() => import('@/owner/AgentPage'));
const Settings = lazy(() => import('@/owner/Settings'));
const Report = lazy(() => import('@/screens/Report'));
const AdminLayout = lazy(() => import('@/admin/AdminLayout'));
const System = lazy(() => import('@/admin/System'));
const Businesses = lazy(() => import('@/admin/Businesses'));
const AdminCalls = lazy(() => import('@/admin/Calls'));
const AdminCall = lazy(() => import('@/admin/Calls').then((m) => ({ default: m.CallPage })));
const AdminNumbers = lazy(() => import('@/admin/Numbers'));
const AdminUsage = lazy(() => import('@/admin/Usage'));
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
          <Route path="/home" element={<Home />} />
          <Route path="/calls" element={<Calls />} />
          <Route path="/calls/:id" element={<CallPage />} />
          <Route path="/numbers" element={<Numbers />} />
          <Route path="/usage" element={<Usage />} />
          <Route path="/agents" element={<Agents />} />
          <Route path="/agents/new" element={<NewAgent />} />
          <Route path="/agents/:id" element={<AgentPage />} />
          <Route path="/agents/:id/setup/:step?" element={<Setup />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/admin/sign-in" element={<SignIn key="admin" area="admin" />} />
          <Route path="/admin" element={<AdminLayout />}>
            <Route index element={<System />} />
            <Route path="businesses" element={<Businesses />} />
            <Route path="calls" element={<AdminCalls />} />
            <Route path="calls/:id" element={<AdminCall />} />
            <Route path="numbers" element={<AdminNumbers />} />
            <Route path="usage" element={<AdminUsage />} />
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

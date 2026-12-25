import { Suspense } from 'react';
import { NavLink, Outlet, useOutletContext } from 'react-router';
import { useLoad } from '@/api';
import { Shell } from '@/ui/Shell';

interface Me { email: string; waiting: { businesses: number; reports: number } }
const PAGES = [
  { to: '/admin', label: 'System' },
  { to: '/admin/businesses', label: 'Businesses', waiting: 'businesses' },
  { to: '/admin/calls', label: 'Calls' },
  { to: '/admin/numbers', label: 'Numbers' },
  { to: '/admin/usage', label: 'Usage' },
  { to: '/admin/reports', label: 'Reports', waiting: 'reports' },
  { to: '/admin/history', label: 'History' },
] as const;

/** The frame stays while the page inside it changes. */
export default function AdminLayout() {
  const { data, reload } = useLoad<Me>('admin', '/me');
  const menu = (
    <nav aria-label="Admin" className="flex gap-x-5 md:max-lg:gap-x-3 md:max-lg:text-sm max-md:order-last max-md:col-span-2 max-md:flex-wrap max-md:gap-x-5 max-[360px]:text-sm">
      {PAGES.map((p) => {
        const waiting = 'waiting' in p ? data?.waiting[p.waiting] : 0;
        return (
          <NavLink key={p.to} to={p.to} end={p.to === '/admin'} className="shell-link">
            {p.label}
            {!!waiting && <span className="rounded-full bg-primary-soft px-1.5 text-xs font-semibold tabular-nums text-primary-active">{waiting}<span className="sr-only"> waiting</span></span>}
          </NavLink>
        );
      })}
    </nav>
  );
  return <Shell area="admin" name={data?.email} menu={menu}><Suspense fallback={<div aria-busy="true" className="h-96" />}><Outlet context={reload} /></Suspense></Shell>;
}

/** Call after a decision, so the numbers in the menu stay right. */
export const useCountAgain = () => useOutletContext<() => void>();

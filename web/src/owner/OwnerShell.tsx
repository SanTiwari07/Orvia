import type { ReactNode } from 'react';
import { NavLink } from 'react-router';
import { useLoad } from '@/api';
import { Shell } from '@/ui/Shell';

/** The frame around every owner page. Settings passes the name, because it can change there. */
export function OwnerShell({ name, children }: { name?: string; children: ReactNode }) {
  const { data } = useLoad<{ business: string }>('owner', '/me');
  const menu = (
    <nav aria-label="Main" className="flex gap-x-5 max-md:order-last max-md:col-span-2 max-md:justify-between max-md:gap-x-2 max-md:text-[0.875rem] max-[22rem]:gap-x-1 max-[22rem]:text-[0.8125rem] lg:gap-x-6">
      <NavLink to="/home" className="shell-link">Home</NavLink>
      <NavLink to="/agents" className="shell-link">Agents</NavLink>
      <NavLink to="/calls" className="shell-link">Calls</NavLink>
      <NavLink to="/numbers" className="shell-link"><span><span className="max-lg:sr-only">Phone </span><span className="max-lg:capitalize">numbers</span></span></NavLink>
      <NavLink to="/usage" className="shell-link">Usage</NavLink>
      <NavLink to="/settings" className="shell-link">Settings</NavLink>
    </nav>
  );
  return <Shell area="owner" name={name ?? data?.business} menu={menu}>{children}</Shell>;
}

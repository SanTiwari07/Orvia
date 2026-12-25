import type { ReactNode } from 'react';
import { NavLink } from 'react-router';
import { useLoad } from '@/api';
import { Shell } from '@/ui/Shell';

/** The frame around every owner page. Settings passes the name, because it can change there. */
export function OwnerShell({ name, children }: { name?: string; children: ReactNode }) {
  const { data } = useLoad<{ business: string }>('owner', '/me');
  const menu = (
    <nav aria-label="Main" className="flex gap-x-6 max-md:order-last max-md:col-span-2">
      <NavLink to="/agents" className="shell-link">Agents</NavLink>
      <NavLink to="/settings" className="shell-link">Settings</NavLink>
    </nav>
  );
  return <Shell area="owner" name={name ?? data?.business} menu={menu}>{children}</Shell>;
}

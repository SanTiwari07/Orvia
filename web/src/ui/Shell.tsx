import { ChevronDown, LogOut } from 'lucide-react';
import { type ReactNode } from 'react';
import { Link, useNavigate } from 'react-router';
import { toast, Toaster } from 'sonner';
import { api, homePath, signInPath, type Area, type ApiError } from '@/api';
import { Logo } from './Logo';
import { btn, Button, Menu } from './kit';

/** The frame around every signed-in page. */
export function Shell({ area, name, children }: { area: Area; name?: string; children: ReactNode }) {
  const navigate = useNavigate();
  const signOut = () => api(area, '/sign-out', { method: 'POST' }).then(() => navigate(signInPath[area], { replace: true }), (e: ApiError) => toast.error(e.message));
  return (
    <div className="min-h-dvh bg-surface">
      <header className="border-b border-line bg-canvas">
        <div className="wrap flex h-16 items-center justify-between gap-4">
          <Link to={homePath[area]} className="flex items-center gap-3 rounded-lg">
            <Logo size={34} />
            {area === 'admin' && <span className="whitespace-nowrap rounded-full bg-night px-2.5 py-0.5 text-sm font-medium text-white">Admin</span>}
          </Link>
          <Menu
            trigger={<button type="button" className={btn('quiet', 'min-w-0 shrink! max-w-[60%]')}><span className="truncate">{name ?? 'Account'}</span><ChevronDown /></button>}
            items={[{ label: 'Sign out', icon: <LogOut />, onSelect: signOut }]}
          />
        </div>
      </header>
      <main className="wrap py-10">{children}</main>
      <Toaster position="bottom-right" />
    </div>
  );
}

/** Shown in place of a page's content when it could not be loaded. */
export function LoadError({ message, retry }: { message: string; retry: () => void }) {
  return (
    <div role="alert" className="flex flex-col items-start gap-4 rounded-[22px] bg-canvas-soft p-8">
      <p className="max-w-[56ch] text-lg">{message}</p>
      <Button onClick={retry}>Try again</Button>
    </div>
  );
}

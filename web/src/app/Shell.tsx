import { Dialog as D } from 'radix-ui';
import { Cable, Headset, House, Menu as MenuIcon, PhoneCall, Search, Settings2, UsersRound, Wrench, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router';
import { Toaster } from 'sonner';
import { isLive } from '@/domain/calls';
import { cx, useNow } from '@/ui/kit';
import { CommandMenu } from './CommandMenu';
import { useStore } from './store';
import { useTheme } from './theme';

export function Wordmark({ className }: { className?: string }) {
  return (
    <span className={cx('inline-flex items-center gap-2 text-[1.0625rem] font-semibold tracking-[-0.02em] text-panel-ink', className)}>
      <svg width="22" height="22" viewBox="0 0 22 22" aria-hidden>
        <path d="M5 6.5c0 11 12-3 12 7" fill="none" stroke="var(--lamp)" strokeWidth="2.4" strokeLinecap="round" />
        <circle cx="5" cy="5" r="3" fill="var(--lamp)" />
        <circle cx="17" cy="16.5" r="2.7" fill="none" stroke="currentColor" strokeWidth="2" />
      </svg>
      Switchboard
    </span>
  );
}

const NAV = [
  { to: '/app', label: 'Overview', icon: House, end: true },
  { to: '/app/agents', label: 'Agents', icon: UsersRound },
  { to: '/app/numbers', label: 'Numbers', icon: Cable },
  { to: '/app/calls', label: 'Calls', icon: PhoneCall },
  { to: '/app/handoffs', label: 'Handoffs', icon: Headset },
];
const MORE = [
  { to: '/app/tools', label: 'Tools', icon: Wrench },
  { to: '/app/settings', label: 'Settings', icon: Settings2 },
];

function useCounts() {
  const now = useNow(1000);
  const live = useStore((s) => s.calls.filter((c) => isLive(c, now)).length);
  const waiting = useStore((s) => s.handoffs.filter((h) => h.status === 'waiting').length);
  return { live, waiting };
}

function Nav({ onNavigate }: { onNavigate?: () => void }) {
  const { live, waiting } = useCounts();
  const item = (n: (typeof NAV)[number]) => (
    <NavLink key={n.to} to={n.to} end={n.end} onClick={onNavigate} className={({ isActive }) => cx('flex h-9 items-center gap-2.5 rounded-lg px-2.5 font-medium transition-colors duration-150 pointer-coarse:h-11', isActive ? 'bg-panel-2 text-panel-ink' : 'text-panel-ink-2 hover:text-panel-ink')}>
      <n.icon size={16} strokeWidth={1.9} aria-hidden />
      <span className="flex-1">{n.label}</span>
      {n.label === 'Calls' && live > 0 && <span className="num inline-flex items-center gap-1.5 text-xs text-panel-ink"><i className="lamp lamp-live !size-2" />{live}<span className="sr-only"> live</span></span>}
      {n.label === 'Handoffs' && waiting > 0 && <span className="num text-xs text-panel-ink">{waiting}<span className="sr-only"> waiting</span></span>}
    </NavLink>
  );
  return (
    <nav aria-label="Main" className="flex flex-1 flex-col gap-0.5">
      {NAV.map(item)}
      <div className="my-3 h-px bg-panel-line" />
      {MORE.map((n) => item(n as (typeof NAV)[number]))}
    </nav>
  );
}

function Workspace() {
  const name = useStore((s) => s.settings.name);
  return (
    <div className="px-2.5 text-xs text-panel-ink-2">
      <p className="truncate font-medium text-panel-ink">{name}</p>
      <p>Synthetic data. No phone line or model is connected.</p>
    </div>
  );
}

export function Shell() {
  const [menu, setMenu] = useState(false);
  const [search, setSearch] = useState(false);
  const theme = useTheme((s) => s.theme);
  const { pathname } = useLocation();
  const { live, waiting } = useCounts();

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); setSearch((s) => !s); }
    };
    addEventListener('keydown', onKey);
    return () => removeEventListener('keydown', onKey);
  }, []);
  useEffect(() => {
    const seg = pathname.split('/')[2];
    document.title = `${seg ? seg.charAt(0).toUpperCase() + seg.slice(1) : 'Overview'} · Switchboard`;
  }, [pathname]);

  return (
    <div className="lg:grid lg:min-h-dvh lg:grid-cols-[14.5rem_minmax(0,1fr)]">
      <a href="#main" className="btn btn-lamp fixed left-3 top-3 z-50 -translate-y-20 focus:translate-y-0">Skip to content</a>

      <aside className="sticky top-0 hidden h-dvh flex-col gap-5 overflow-y-auto bg-panel px-3 py-4 lg:flex">
        <Link to="/" className="rounded-md px-2.5 py-1"><Wordmark /></Link>
        <button type="button" onClick={() => setSearch(true)} className="flex h-9 items-center gap-2.5 rounded-lg border border-panel-line px-2.5 text-panel-ink-2 transition-colors duration-150 hover:text-panel-ink">
          <Search size={15} aria-hidden />
          <span className="flex-1 text-left">Find anything</span>
          <kbd className="font-sans text-xs">⌘K</kbd>
        </button>
        <Nav />
        <Workspace />
      </aside>

      <header className="sticky top-0 z-30 flex h-14 items-center justify-between bg-panel px-4 lg:hidden">
        <Link to="/app"><Wordmark /></Link>
        <div className="-mr-2 flex">
          <button type="button" aria-label="Find anything" onClick={() => setSearch(true)} className="btn btn-icon !size-11 text-panel-ink"><Search className="!size-[18px]" /></button>
          <button type="button" aria-label="Open menu" onClick={() => setMenu(true)} className="btn btn-icon !size-11 text-panel-ink"><MenuIcon className="!size-5" /></button>
        </div>
      </header>

      <main id="main" tabIndex={-1} className="min-w-0 px-4 pb-28 pt-6 outline-none sm:px-6 lg:px-10 lg:pb-16 lg:pt-8">
        <div className="mx-auto max-w-[72rem]"><Outlet /></div>
      </main>

      <nav aria-label="Sections" className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] lg:hidden">
        {NAV.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => cx('relative flex h-14 flex-col items-center justify-center gap-0.5 text-xs font-medium', isActive ? 'text-ink' : 'text-ink-3')}>
            <n.icon size={19} strokeWidth={1.9} aria-hidden />
            {n.label}
            {((n.label === 'Calls' && live > 0) || (n.label === 'Handoffs' && waiting > 0)) && <i className="lamp absolute left-1/2 top-2 ml-2 !size-2 ring-2 ring-surface" />}
          </NavLink>
        ))}
      </nav>

      <D.Root open={menu} onOpenChange={setMenu}>
        <D.Portal>
          <D.Overlay className="overlay fixed inset-0 z-40 bg-[oklch(0.16_0.03_215/0.5)]" />
          <D.Content aria-describedby={undefined} className="drawer fixed inset-y-0 left-0 z-50 flex w-72 flex-col gap-5 bg-panel p-4 outline-none">
            <div className="flex items-center justify-between">
              <D.Title><Wordmark /></D.Title>
              <D.Close aria-label="Close menu" className="btn btn-icon !size-11 text-panel-ink"><X className="!size-5" /></D.Close>
            </div>
            <Nav onNavigate={() => setMenu(false)} />
            <Workspace />
          </D.Content>
        </D.Portal>
      </D.Root>

      <CommandMenu open={search} onOpenChange={setSearch} />
      <Toaster theme={theme} position="bottom-right" mobileOffset={{ bottom: 72 }} toastOptions={{ classNames: { toast: '!bg-panel !text-panel-ink !border-panel-line !rounded-lg !shadow-2', description: '!text-panel-ink-2', actionButton: '!bg-lamp !text-[oklch(0.24_0.04_215)] !font-semibold' } }} />
    </div>
  );
}

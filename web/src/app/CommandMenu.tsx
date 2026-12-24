import { Command } from 'cmdk';
import { Dialog as D } from 'radix-ui';
import { Cable, Headset, House, Moon, PhoneCall, Plus, Settings2, Sun, UsersRound, Wrench } from 'lucide-react';
import type { ReactNode } from 'react';
import { useNavigate } from 'react-router';
import { Plug } from '@/ui/kit';
import { useStore } from './store';
import { useTheme } from './theme';

export function CommandMenu({ open, onOpenChange }: { open: boolean; onOpenChange: (b: boolean) => void }) {
  const go = useNavigate();
  const { agents, calls, lines } = useStore();
  const { setTheme } = useTheme();
  const act = (f: () => void) => () => { onOpenChange(false); f(); };
  const Item = ({ value, icon, children, hint, run }: { value: string; icon: ReactNode; children: ReactNode; hint?: string; run: () => void }) => (
    <Command.Item value={value} onSelect={act(run)} className="flex cursor-default items-center gap-2.5 rounded-md px-2.5 py-2 data-[selected=true]:bg-sunken pointer-coarse:py-3 [&>svg]:size-4 [&>svg]:shrink-0">
      {icon}<span className="min-w-0 flex-1 truncate">{children}</span>{hint && <span className="num text-sm text-ink-3">{hint}</span>}
    </Command.Item>
  );
  const group = '[&_[cmdk-group-heading]]:px-2.5 [&_[cmdk-group-heading]]:pb-1 [&_[cmdk-group-heading]]:pt-3 [&_[cmdk-group-heading]]:text-xs [&_[cmdk-group-heading]]:text-ink-3';
  return (
    <D.Root open={open} onOpenChange={onOpenChange}>
      <D.Portal>
        <D.Overlay className="fixed inset-0 z-40 bg-[oklch(0.16_0.03_215/0.5)]" />
        <D.Content aria-describedby={undefined} className="fixed left-1/2 top-[12dvh] z-50 w-[calc(100vw-2rem)] max-w-xl -translate-x-1/2 overflow-hidden rounded-xl border border-line bg-surface shadow-2 outline-none">
          <D.Title className="sr-only">Find anything</D.Title>
          <Command loop>
            <Command.Input placeholder="Find an agent, number, call or page" className="h-12 w-full border-b border-line bg-transparent px-4 text-lg outline-none placeholder:text-ink-3" />
            <Command.List className="max-h-[min(24rem,60dvh)] overflow-y-auto p-1.5 pb-2">
              <Command.Empty className="px-3 py-8 text-ink-2">Nothing matches. Try an agent’s name or the last digits of a number.</Command.Empty>
              <Command.Group heading="Agents" className={group}>
                {agents.map((a) => <Item key={a.id} value={`agent ${a.name} ${a.draft.organisation}`} icon={<Plug cord={a.cord} />} hint={a.draft.organisation} run={() => go(`/app/agents/${a.id}`)}>{a.name}</Item>)}
                <Item value="new agent create prepare" icon={<Plus />} run={() => go('/app/agents/new')}>Prepare a new agent</Item>
              </Command.Group>
              <Command.Group heading="Go to" className={group}>
                {([['Overview', '/app', <House />], ['Agents', '/app/agents', <UsersRound />], ['Numbers', '/app/numbers', <Cable />], ['Calls', '/app/calls', <PhoneCall />], ['Handoffs', '/app/handoffs', <Headset />], ['Tools', '/app/tools', <Wrench />], ['Settings', '/app/settings', <Settings2 />]] as [string, string, ReactNode][]).map(([l, to, i]) => <Item key={to} value={`go ${l}`} icon={i} run={() => go(to)}>{l}</Item>)}
              </Command.Group>
              <Command.Group heading="Numbers" className={group}>
                {lines.map((l) => <Item key={l.id} value={`number ${l.number} ${l.number.replace(/\D/g, '')} ${l.label}`} icon={<Cable />} hint={l.label} run={() => go('/app/numbers')}>{l.number}</Item>)}
              </Command.Group>
              <Command.Group heading="Recent calls" className={group}>
                {calls.slice(0, 8).map((c) => <Item key={c.id} value={`call ${c.caller} ${c.caller.replace(/\D/g, '')} ${c.topic} ${c.id}`} icon={<PhoneCall />} hint={c.caller} run={() => go(`/app/calls/${c.id}`)}>{c.topic}</Item>)}
              </Command.Group>
              <Command.Group heading="Appearance" className={group}>
                <Item value="use light theme appearance" icon={<Sun />} run={() => setTheme('light')}>Use light theme</Item>
                <Item value="use dark theme appearance" icon={<Moon />} run={() => setTheme('dark')}>Use dark theme</Item>
              </Command.Group>
            </Command.List>
          </Command>
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}

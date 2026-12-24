import { Ellipsis, Pencil, RotateCcw, Trash2 } from 'lucide-react';
import { useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate, useOutletContext, useParams } from 'react-router';
import { toast } from 'sonner';
import { draftState, useStore } from '@/app/store';
import type { Agent } from '@/domain/types';
import { Button, btn, cx, Field, Menu, Modal, Plug, plural, Status } from '@/ui/kit';
import { draftLabel } from '../Agents';
import { NotFound } from '../NotFound';

export const useAgent = () => useOutletContext<Agent>();

export function AgentLayout() {
  const { agentId } = useParams();
  const { agents, lines, calls, renameAgent, deleteAgent, discardDraft } = useStore();
  const go = useNavigate();
  const { pathname } = useLocation();
  const agent = agents.find((a) => a.id === agentId);
  const [rename, setRename] = useState<string | null>(null);
  const [confirm, setConfirm] = useState<'delete' | 'discard' | null>(null);
  if (!agent) return <NotFound what="agent" />;

  const st = draftState(agent);
  const d = draftLabel(agent);
  const on = lines.filter((l) => agent.releases.some((r) => r.id === l.releaseId));
  const next = {
    incomplete: { to: 'setup#knowledge', label: 'Answer questions' },
    untested: { to: 'gate', label: 'Run the gate' },
    blocked: { to: 'gate', label: 'See what failed' },
    ready: { to: 'gate', label: 'Review and approve' },
    released: on.length ? { to: 'try', label: 'Try a call' } : { to: '/app/numbers', label: 'Connect a number' },
  }[st];

  return (
    <>
      <header className="flex flex-wrap items-start justify-between gap-x-6 gap-y-4">
        <div className="flex min-w-0 items-start gap-3.5">
          <Plug cord={agent.cord} size={36} className="mt-0.5" />
          <div className="min-w-0">
            <h1 className="truncate text-2xl font-semibold tracking-[-0.015em]">{agent.name}</h1>
            <p className="mt-0.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-ink-2">
              <span>{agent.draft.organisation || 'No organisation set'}</span>
              <Status tone={d.tone}>{d.text}</Status>
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {!pathname.endsWith(`/${next.to.split('#')[0]}`) && <Link to={next.to} className={btn('primary')}>{next.label}</Link>}
          <Menu
            trigger={<Button aria-label="More actions" className="btn-icon"><Ellipsis /></Button>}
            items={[
              { label: 'Rename', icon: <Pencil />, onSelect: () => setRename(agent.name) },
              { label: 'Discard draft changes', icon: <RotateCcw />, onSelect: () => setConfirm('discard'), disabled: !agent.releases.length || st === 'released' },
              { label: 'Delete agent', icon: <Trash2 />, onSelect: () => setConfirm('delete'), danger: true },
            ]}
          />
        </div>
      </header>

      <nav aria-label={`${agent.name} sections`} className="-mx-4 mb-7 mt-5 flex gap-6 overflow-x-auto border-b border-line px-4 sm:mx-0 sm:px-0">
        {[['setup', 'Setup'], ['try', 'Try it'], ['gate', 'Release gate'], ['releases', 'Releases']].map(([to, label]) => (
          <NavLink key={to} to={to} className={({ isActive }) => cx('-mb-px whitespace-nowrap border-b-2 py-2.5 font-medium transition-colors duration-150', isActive ? 'border-primary text-ink' : 'border-transparent text-ink-2 hover:text-ink')}>
            {label}{to === 'releases' && agent.releases.length > 0 && <span className="num ml-1.5 text-ink-3">{agent.releases.length}</span>}
          </NavLink>
        ))}
      </nav>

      <Outlet context={agent} key={agent.id} />

      <Modal open={rename !== null} onOpenChange={(o) => !o && setRename(null)} title="Rename agent"
        footer={<><Button onClick={() => setRename(null)}>Cancel</Button><Button variant="primary" disabled={!rename?.trim()} onClick={() => { renameAgent(agent.id, rename!.trim()); setRename(null); }}>Rename</Button></>}>
        <Field label="Name" htmlFor="rename" hint="Callers never hear this name."><input id="rename" className="input" value={rename ?? ''} onChange={(e) => setRename(e.target.value)} /></Field>
      </Modal>
      <Modal open={confirm === 'discard'} onOpenChange={(o) => !o && setConfirm(null)} title="Discard draft changes?" description={`The draft goes back to release ${agent.releases[0]?.version}. This cannot be undone.`}
        footer={<><Button onClick={() => setConfirm(null)}>Keep changes</Button><Button variant="danger" onClick={() => { discardDraft(agent.id); setConfirm(null); toast('Draft changes discarded'); }}>Discard changes</Button></>} />
      <Modal open={confirm === 'delete'} onOpenChange={(o) => !o && setConfirm(null)} title={`Delete ${agent.name}?`}
        description={on.length ? `${agent.name} is answering ${on.map((l) => l.number).join(' and ')}. Disconnect it first, then delete it.` : `This removes the draft and ${plural(agent.releases.length, 'release')}. Its ${plural(calls.filter((c) => c.agentId === agent.id).length, 'past call')} stay in the log.`}
        footer={on.length ? <><Button onClick={() => setConfirm(null)}>Cancel</Button><Link to="/app/numbers" className={btn('primary')}>Go to numbers</Link></> : <><Button onClick={() => setConfirm(null)}>Keep agent</Button><Button variant="danger" onClick={() => { deleteAgent(agent.id); go('/app/agents'); toast(`${agent.name} deleted`); }}>Delete agent</Button></>} />
    </>
  );
}

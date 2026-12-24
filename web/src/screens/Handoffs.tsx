import { ArrowLeft, Copy, PhoneOutgoing } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import { toast } from 'sonner';
import { useStore } from '@/app/store';
import type { Handoff } from '@/domain/types';
import { ago, Button, cx, Empty, Field, PageHeader, Plug, Segmented, Status, useNow } from '@/ui/kit';
import { NotFound } from './NotFound';

type Tab = 'open' | 'resolved';

export function Handoffs() {
  const { handoffId } = useParams();
  const go = useNavigate();
  const now = useNow(15_000);
  const { handoffs, agents } = useStore();
  const picked = handoffs.find((h) => h.id === handoffId);
  const [tab, setTab] = useState<Tab>(picked?.status === 'resolved' ? 'resolved' : 'open');
  const list = handoffs.filter((h) => (tab === 'resolved') === (h.status === 'resolved')).sort((a, b) => Number(b.urgent) - Number(a.urgent) || Number(a.status !== 'waiting') - Number(b.status !== 'waiting') || b.at - a.at);
  if (handoffId && !picked) return <NotFound what="handoff" />;
  const selected = picked ?? (list[0] as Handoff | undefined);
  const count = (t: Tab) => handoffs.filter((h) => (t === 'resolved') === (h.status === 'resolved')).length;

  return (
    <>
      {handoffId && <h1 className="sr-only lg:hidden">Handoff</h1>}
      <div className={cx(picked && 'hidden lg:block')}>
        <PageHeader title="Handoffs" lead="Requests that need a person, with everything the caller already said.">
          <Segmented label="Show" value={tab} onChange={(t) => { setTab(t); go('/app/handoffs'); }} options={[{ value: 'open', label: `Open ${count('open')}` }, { value: 'resolved', label: `Resolved ${count('resolved')}` }]} />
        </PageHeader>
      </div>
      {!list.length && !picked ? (
        <Empty title={tab === 'open' ? 'Nobody is waiting' : 'Nothing resolved yet'}>{tab === 'open' ? 'When an agent reaches its limits or a caller asks for a person, the request appears here with a summary.' : 'Requests you finish are kept here with your note.'}</Empty>
      ) : (
        <div className="grid grid-cols-1 items-start gap-8 lg:grid-cols-[21rem_minmax(0,1fr)]">
          <ul className={cx('sheet-surface divide-y divide-line overflow-hidden', picked && 'hidden lg:block')}>
            {list.map((h) => {
              const a = agents.find((x) => x.id === h.agentId);
              const on = selected?.id === h.id;
              return (
                <li key={h.id}>
                  <Link to={`/app/handoffs/${h.id}`} aria-current={on ? 'true' : undefined} className={cx('block px-4 py-3', on ? 'lg:bg-select' : 'row-link')}>
                    <span className="flex items-center justify-between gap-3 text-sm"><span className="flex min-w-0 items-center gap-2 text-ink-2">{a && <Plug cord={a.cord} />}<span className="truncate">{a?.name ?? 'Deleted agent'}</span></span><span className="shrink-0 text-ink-3">{ago(h.at, now)}</span></span>
                    <span className="mt-1 line-clamp-2 font-medium">{h.request}</span>
                    <span className="mt-1 block text-sm">{h.urgent && h.status !== 'resolved' ? <Status tone="bad">Urgent</Status> : <span className="text-ink-2">{h.status === 'waiting' ? `Waiting for the ${h.destination.toLowerCase()}` : h.status === 'claimed' ? `${h.claimedBy} is on it` : `Resolved by ${h.claimedBy}`}</span>}</span>
                  </Link>
                </li>
              );
            })}
          </ul>
          {selected && <Detail key={selected.id} h={selected} now={now} back={!!picked} onDone={() => go('/app/handoffs')} />}
        </div>
      )}
    </>
  );
}

function Detail({ h, now, back, onDone }: { h: Handoff; now: number; back: boolean; onDone: () => void }) {
  const { agents, calls, claim, resolve, reopen } = useStore();
  const [closing, setClosing] = useState(false);
  const [note, setNote] = useState('');
  const agent = agents.find((a) => a.id === h.agentId);
  const call = calls.find((c) => c.id === h.callId);
  return (
    <article className={cx('min-w-0', !back && 'hidden lg:block')}>
      <Link to="/app/handoffs" className="mb-4 inline-flex items-center gap-1.5 text-ink-2 lg:hidden"><ArrowLeft size={15} />Handoffs</Link>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <h2 className="max-w-[40ch] text-xl font-semibold tracking-[-0.01em]">{h.request}</h2>
        <div className="flex gap-2">
          {h.status === 'waiting' && <Button variant="primary" onClick={() => { claim(h.id); toast('This one is yours'); }}>Take this</Button>}
          {h.status === 'claimed' && !closing && <Button variant="primary" onClick={() => setClosing(true)}>Mark resolved</Button>}
          {h.status === 'resolved' && <Button onClick={() => reopen(h.id)}>Reopen</Button>}
        </div>
      </div>
      <p className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1 text-ink-2">{h.urgent && h.status !== 'resolved' && <Status tone="bad">Urgent</Status>}<span>{h.reason}</span><span>{ago(h.at, now)}</span>{h.claimedBy && <span>{h.status === 'resolved' ? `Resolved by ${h.claimedBy}` : `${h.claimedBy} is on it`}</span>}</p>

      {closing && (
        <form className="arrive mt-5 rounded-xl bg-select p-4" onSubmit={(e) => { e.preventDefault(); resolve(h.id, note.trim()); toast.success('Resolved', { action: { label: 'Undo', onClick: () => reopen(h.id) } }); onDone(); }}>
          <Field label="What was the outcome?" htmlFor="outcome"><input id="outcome" autoFocus className="input" value={note} onChange={(e) => setNote(e.target.value)} placeholder="Called back and corrected the invoice" /></Field>
          <div className="mt-3 flex gap-2"><Button type="submit" variant="primary" disabled={!note.trim()}>Resolve</Button><Button onClick={() => setClosing(false)}>Cancel</Button></div>
        </form>
      )}

      <dl className="mt-6 divide-y divide-line border-y border-line [&>div]:grid [&>div]:gap-x-6 [&>div]:gap-y-1 [&>div]:py-3.5 sm:[&>div]:grid-cols-[10rem_minmax(0,1fr)] [&_dt]:text-ink-3">
        {h.resolution && <div><dt>Outcome</dt><dd className="font-medium">{h.resolution}</dd></div>}
        <div><dt>Still to do</dt><dd className="font-medium">{h.unresolved}</dd></div>
        <div><dt>Already told us</dt><dd><ul className="space-y-1">{h.collected.map((c) => <li key={c.label}>{c.label}: <span className="font-medium">{c.value}</span></li>)}</ul></dd></div>
        <div><dt>Already done</dt><dd>{h.completed.length ? <ul className="space-y-1">{h.completed.map((c) => <li key={c}>{c}</li>)}</ul> : 'Nothing yet. No records were changed.'}</dd></div>
        <div><dt>Call back on</dt><dd className="num flex flex-wrap items-center gap-2"><PhoneOutgoing size={15} className="text-ink-3" aria-hidden /><span className="font-medium">{h.caller}</span><Button variant="quiet" className="!h-7" onClick={() => navigator.clipboard.writeText(h.caller).then(() => toast('Number copied'), () => toast.error('Could not copy the number'))}><Copy />Copy</Button><span className="basis-full text-sm text-ink-3">The number is not proof of who is calling. Verify before sharing records.</span></dd></div>
        <div><dt>Handled by</dt><dd className="flex items-center gap-2">{agent && <Plug cord={agent.cord} />}{agent?.name ?? 'Deleted agent'}{call && <> release {call.version}</>}</dd></div>
      </dl>
      {call && <Link to={`/app/calls/${call.id}`} className="link mt-4 inline-block">Read the whole call</Link>}
    </article>
  );
}

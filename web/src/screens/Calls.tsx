import { PhoneIncoming, Search } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { useStore } from '@/app/store';
import { callLatencies, isLive, median, OUTCOME_LABEL } from '@/domain/calls';
import type { Call } from '@/domain/types';
import { ago, Button, clock, cx, Empty, PageHeader, Pick, Plug, secs, useNow } from '@/ui/kit';

export function CallTable({ calls, now }: { calls: Call[]; now: number }) {
  const { agents, settings } = useStore();
  const go = useNavigate();
  if (!calls.length) return <p className="border-y border-line py-6 text-ink-2">No calls here yet. Connect a number, then simulate a call to see one.</p>;
  return (
    <div className="sheet-surface overflow-hidden">
      <table className="w-full table-fixed text-left">
        <thead className="hidden text-sm text-ink-3 md:table-header-group">
          <tr className="border-b border-line [&>th]:px-3 [&>th]:py-2 [&>th]:font-medium">
            <th className="!pl-5">Call</th><th className="w-[24%]">Answered by</th><th className="w-[15%]">Outcome</th><th className="hidden w-[11%] lg:table-cell">Response</th><th className="w-[8%]">Length</th><th className="w-[17%] !pr-5 text-right">When</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {calls.map((c) => {
            const a = agents.find((x) => x.id === c.agentId);
            const live = isLive(c, now);
            const m = median(callLatencies(c));
            return (
              <tr key={c.id} onClick={(e) => { if (!(e.target as HTMLElement).closest('a')) go(`/app/calls/${c.id}`); }} className="row-link grid cursor-pointer grid-cols-[minmax(0,1fr)_auto] gap-x-3 px-4 py-3 md:table-row md:p-0 [&>td]:md:px-3 [&>td]:md:py-3">
                <td className="min-w-0 md:!pl-5"><Link to={`/app/calls/${c.id}`} className="block truncate rounded font-medium">{live ? 'In progress' : c.topic}</Link><span className="num text-sm text-ink-3">{c.caller}</span></td>
                <td className="col-start-1 min-w-0"><span className="flex min-w-0 items-center gap-2">{a && <Plug cord={a.cord} />}<span className="truncate">{a?.name ?? 'Deleted agent'}</span><span className="num text-ink-3 shrink-0 whitespace-nowrap">v{c.version}</span></span></td>
                <td className="col-start-2 row-start-1 text-right md:text-left">{live ? <span className="inline-flex items-center gap-2 font-medium"><i className="lamp lamp-live ring-1 ring-ink/15" />Live</span> : <span className={cx(c.outcome === 'resolved' ? 'text-ink' : 'text-ink-2')}>{OUTCOME_LABEL[c.outcome]}</span>}</td>
                <td className="hidden lg:table-cell">{m ? <span className={cx(m > settings.targetMs && 'text-warn')}>{secs(m)}</span> : <span className="text-ink-3">None</span>}</td>
                <td className="hidden md:table-cell">{clock(live ? now - c.startedAt : c.duration)}</td>
                <td className="col-start-2 row-start-2 whitespace-nowrap text-right text-ink-3 md:!pr-5">{live ? 'now' : ago(c.startedAt, now)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export function Calls() {
  const now = useNow(1000);
  const go = useNavigate();
  const { calls, agents, lines, simulateCall } = useStore();
  const [agent, setAgent] = useState('all');
  const [outcome, setOutcome] = useState('all');
  const [q, setQ] = useState('');
  const needle = q.trim().toLowerCase();
  const digits = needle.replace(/\D/g, '');
  const match = (c: Call) =>
    (agent === 'all' || c.agentId === agent) &&
    (outcome === 'all' || (outcome === 'live' ? isLive(c, now) : !isLive(c, now) && c.outcome === outcome)) &&
    (!needle || c.topic.toLowerCase().includes(needle) || c.id.includes(needle) || (digits.length > 1 && c.caller.replace(/\D/g, '').includes(digits)) || c.events.some((e) => 'text' in e && e.text.toLowerCase().includes(needle)));
  const shown = calls.filter(match).sort((a, b) => Number(isLive(b, now)) - Number(isLive(a, now)) || b.startedAt - a.startedAt);
  const filtered = agent !== 'all' || outcome !== 'all' || !!needle;
  const connected = lines.filter((l) => l.releaseId);

  return (
    <>
      <PageHeader title="Calls" lead="Every call, with the exact release that answered it.">
        <Button disabled={!connected.length} onClick={() => { const l = connected.find((x) => !calls.some((c) => c.lineId === x.id && isLive(c, now))) ?? connected[0]; const id = simulateCall(l.id); if (id) go(`/app/calls/${id}`); }}><PhoneIncoming />Simulate a call</Button>
      </PageHeader>
      {!calls.length ? (
        <Empty title="No calls yet">When a connected number rings, the call appears here while it is still going on.</Empty>
      ) : (
        <>
          <div className="mb-4 flex flex-wrap gap-2">
            <div className="relative min-w-52 flex-1"><Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-3" aria-hidden /><input type="search" aria-label="Search calls" className="input !pl-9" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search what was said, or a number" /></div>
            <Pick label="Agent" className="!w-auto min-w-40 flex-1 sm:flex-none" value={agent} onChange={setAgent} options={[{ value: 'all', label: 'All agents' }, ...agents.map((a) => ({ value: a.id, label: a.name }))]} />
            <Pick label="Outcome" className="!w-auto min-w-40 flex-1 sm:flex-none" value={outcome} onChange={setOutcome} options={[{ value: 'all', label: 'Any outcome' }, { value: 'live', label: 'Live now' }, ...Object.entries(OUTCOME_LABEL).map(([value, label]) => ({ value, label }))]} />
          </div>
          {shown.length ? <CallTable calls={shown} now={now} /> : <Empty title="No calls match" action={filtered && <Button onClick={() => { setAgent('all'); setOutcome('all'); setQ(''); }}>Clear filters</Button>}>Try fewer words, or another agent or outcome.</Empty>}
        </>
      )}
    </>
  );
}

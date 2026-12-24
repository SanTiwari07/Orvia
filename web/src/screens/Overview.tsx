import { ArrowRight, Headset, PhoneIncoming, ShieldAlert, CircleHelp, ShieldCheck } from 'lucide-react';
import type { ReactNode } from 'react';
import { Link, useNavigate } from 'react-router';
import { draftState, findRelease, useStore } from '@/app/store';
import { isLive, visibleEvents } from '@/domain/calls';
import { summarise } from '@/domain/gate';
import { openQuestions } from '@/domain/spec';
import type { Call } from '@/domain/types';
import { ago, btn, Button, clock, cx, Empty, Plug, plural, useNow } from '@/ui/kit';
import { CallTable } from './Calls';

export function Overview() {
  const now = useNow(1000);
  const { agents, lines, calls, handoffs, simulateCall } = useStore();
  const go = useNavigate();
  const live = calls.filter((c) => isLive(c, now));
  const waiting = handoffs.filter((h) => h.status === 'waiting');

  const todo: { key: string; icon: ReactNode; title: string; detail: string; to: string; action: string; tone?: string }[] = [
    ...waiting.map((h) => ({ key: h.id, icon: <Headset />, title: h.request, detail: `${agents.find((a) => a.id === h.agentId)?.name ?? 'Agent'} passed this to the ${h.destination.toLowerCase()} ${ago(h.at, now)}`, to: `/app/handoffs/${h.id}`, action: 'Pick up', tone: h.urgent ? 'text-bad' : 'text-ink-2' })),
    ...agents.flatMap((a) => {
      const st = draftState(a);
      const next = (a.releases[0]?.version ?? 0) + 1;
      if (st === 'blocked') return [{ key: a.id, icon: <ShieldAlert />, title: `${a.name} release ${next} is blocked`, detail: summarise(a.runs[0]).failed.map((f) => f.outcome).join(' '), to: `/app/agents/${a.id}/gate`, action: 'See why', tone: 'text-bad' }];
      if (st === 'incomplete') return [{ key: a.id, icon: <CircleHelp />, title: `${a.name} is missing ${plural(openQuestions(a.draft).length, 'fact')}`, detail: openQuestions(a.draft).map((q) => q.topic).join(', '), to: `/app/agents/${a.id}/setup#knowledge`, action: 'Answer', tone: 'text-warn' }];
      if (st === 'ready') return [{ key: a.id, icon: <ShieldCheck />, title: `${a.name} release ${next} passed every check`, detail: 'Waiting for your approval', to: `/app/agents/${a.id}/gate`, action: 'Review', tone: 'text-good' }];
      return [];
    }),
  ];

  const headline = live.length ? `${plural(live.length, 'call')} in progress` : 'All lines are quiet';
  const firstLine = lines.find((l) => l.releaseId && !live.some((c) => c.lineId === l.id));

  if (!agents.length)
    return (
      <>
        <h1 className="mb-6 text-2xl font-semibold tracking-[-0.015em]">Set up your first agent</h1>
        <Empty title="Nothing is answering your numbers yet" action={<Link to="/app/agents/new" className={btn('primary')}>Prepare an agent</Link>}>
          Describe a job and add what the agent should know. You’ll get a draft to review, and it can only take calls once it passes the release gate.
        </Empty>
      </>
    );

  return (
    <>
      <header className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-[-0.015em]">
          {headline}
          <span className="text-ink-3">{todo.length ? `, ${plural(todo.length, 'thing')} for you` : ', nothing waiting for you'}</span>
        </h1>
        <Button disabled={!firstLine} onClick={() => { const id = firstLine && simulateCall(firstLine.id); if (id) go(`/app/calls/${id}`); }}><PhoneIncoming />Simulate a call</Button>
      </header>

      <section aria-label="Lines" className="overflow-hidden rounded-xl bg-panel text-panel-ink">
        <ul>
          {lines.map((l) => {
            const r = findRelease(agents, l.releaseId);
            const a = agents.find((x) => x.id === r?.agentId);
            const onLine = live.filter((c) => c.lineId === l.id);
            return (
              <li key={l.id} className="grid grid-cols-[auto_minmax(0,1fr)] items-center gap-x-4 gap-y-1 border-b border-panel-line px-4 py-3.5 last:border-0 sm:px-5 md:grid-cols-[auto_11rem_minmax(0,3.5rem)_13rem_minmax(0,1fr)]">
                <span className={cx('lamp !size-3', onLine.length ? 'lamp-live' : '!bg-panel-2 ring-1 ring-inset ring-panel-ink-2/50')} aria-hidden />
                <div className="min-w-0">
                  <p className="num font-semibold">{l.number}</p>
                  <p className="truncate text-sm text-panel-ink-2">{l.label}</p>
                </div>
                <svg viewBox="0 0 56 20" preserveAspectRatio="none" className="hidden h-5 w-full md:block" aria-hidden>
                  {a ? <path d="M0 6 C 18 24, 38 24, 56 6" fill="none" stroke={`var(--cord-${a.cord})`} strokeWidth="3" strokeLinecap="round" vectorEffect="non-scaling-stroke" /> : <path d="M0 10 H56" stroke="var(--panel-line)" strokeWidth="1.5" strokeDasharray="3 5" vectorEffect="non-scaling-stroke" />}
                </svg>
                <div className="col-start-2 min-w-0 md:col-start-auto">
                  {a && r ? (
                    <Link to={`/app/agents/${a.id}/releases`} className="inline-flex max-w-full items-center gap-2 rounded font-medium hover:underline"><Plug cord={a.cord} /><span className="truncate">{a.name}</span><span className="num text-panel-ink-2 shrink-0 whitespace-nowrap">v{r.version}</span></Link>
                  ) : (
                    <Link to="/app/numbers" className="text-panel-ink-2 underline-offset-3 hover:text-panel-ink hover:underline">Connect an agent</Link>
                  )}
                </div>
                <div className="col-start-2 min-w-0 md:col-start-auto">
                  {onLine.length ? onLine.map((c) => <LiveLine key={c.id} call={c} now={now} />) : <p className="hidden text-sm text-panel-ink-2 md:block">{r ? lastCall(calls, l.id, now) : 'Callers go to your fallback number'}</p>}
                </div>
              </li>
            );
          })}
        </ul>
      </section>

      {todo.length > 0 && (
        <section className="mt-9">
          <h2 className="mb-2 text-lg font-semibold">For you</h2>
          <ul className="sheet-surface divide-y divide-line overflow-hidden">
            {todo.map((t) => (
              <li key={t.key}>
                <Link to={t.to} className="row-link group flex items-center gap-3.5 px-4 py-3 sm:px-5">
                  <span className={cx('shrink-0 [&_svg]:size-[18px]', t.tone)} aria-hidden>{t.icon}</span>
                  <span className="min-w-0 flex-1">
                    <span className="line-clamp-2 font-medium sm:line-clamp-1">{t.title}</span>
                    <span className="line-clamp-2 text-sm text-ink-2 sm:line-clamp-1">{t.detail}</span>
                  </span>
                  <span className="link hidden shrink-0 items-center gap-1 text-sm sm:inline-flex">{t.action}<ArrowRight size={14} className="transition-transform duration-150 group-hover:translate-x-0.5" /></span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="mt-9">
        <div className="mb-2 flex items-baseline justify-between"><h2 className="text-lg font-semibold">Recent calls</h2><Link to="/app/calls" className="link text-sm">All calls</Link></div>
        <CallTable calls={calls.filter((c) => !isLive(c, now)).slice(0, 5)} now={now} />
      </section>
    </>
  );
}

function lastCall(calls: Call[], lineId: string, now: number) {
  const c = calls.find((x) => x.lineId === lineId);
  return c ? `Last call ${ago(c.startedAt, now)}` : 'No calls yet';
}

function LiveLine({ call, now }: { call: Call; now: number }) {
  const said = visibleEvents(call, now).filter((e) => e.kind === 'agent' || e.kind === 'caller').at(-1);
  return (
    <Link to={`/app/calls/${call.id}`} className="group flex min-w-0 items-baseline gap-2.5 rounded">
      <span className="num w-8 shrink-0 text-lamp">{clock(now - call.startedAt)}</span>
      <span className="min-w-0 flex-1 truncate text-sm text-panel-ink group-hover:underline">
        {said ? <><span className="text-panel-ink-2">{said.kind === 'caller' ? 'Caller: ' : 'Agent: '}</span>{'text' in said ? said.text : ''}</> : 'Connecting'}
      </span>
    </Link>
  );
}

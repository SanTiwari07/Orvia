import { ChevronRight, Plus } from 'lucide-react';
import { Link } from 'react-router';
import { draftState, useStore, type DraftState } from '@/app/store';
import { openQuestions } from '@/domain/spec';
import { summarise } from '@/domain/gate';
import type { Agent } from '@/domain/types';
import { ago, btn, Empty, PageHeader, Plug, plural, Status, type Tone } from '@/ui/kit';

export function draftLabel(a: Agent): { tone: Tone; text: string } {
  const st: DraftState = draftState(a);
  const next = (a.releases[0]?.version ?? 0) + 1;
  switch (st) {
    case 'released': return { tone: 'plain', text: 'No unreleased changes' };
    case 'blocked': return { tone: 'bad', text: `Release ${next} blocked by ${plural(summarise(a.runs[0]).failed.length, 'check')}` };
    case 'ready': return { tone: 'good', text: `Release ${next} ready to approve` };
    case 'incomplete': return { tone: 'warn', text: `Missing ${plural(openQuestions(a.draft).length, 'fact')}` };
    case 'untested': return { tone: 'warn', text: `Release ${next} not tested yet` };
  }
}

export function Agents() {
  const { agents, lines } = useStore();
  return (
    <>
      <PageHeader title="Agents" lead="Each agent has its own knowledge, permissions and limits. They share one engine and never each other’s data.">
        <Link to="/app/agents/new" className={btn('primary')}><Plus />Prepare an agent</Link>
      </PageHeader>
      {!agents.length ? (
        <Empty title="No agents yet" action={<Link to="/app/agents/new" className={btn('primary')}>Prepare an agent</Link>}>Start from a job description. Switchboard drafts the rest and tells you what is missing.</Empty>
      ) : (
        <ul className="sheet-surface divide-y divide-line overflow-hidden">
          {agents.map((a) => {
            const on = lines.filter((l) => a.releases.some((r) => r.id === l.releaseId));
            const d = draftLabel(a);
            return (
              <li key={a.id}>
                <Link to={`/app/agents/${a.id}`} className="row-link grid grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-x-4 gap-y-2 px-4 py-4 sm:px-5 lg:grid-cols-[auto_minmax(0,1.2fr)_minmax(0,1fr)_minmax(0,1fr)_auto]">
                  <Plug cord={a.cord} size={28} />
                  <div className="min-w-0">
                    <h2 className="truncate text-lg font-semibold">{a.name}</h2>
                    <p className="truncate text-ink-2">{a.draft.organisation || 'No organisation set'}</p>
                  </div>
                  <div className="col-start-2 min-w-0 lg:col-start-auto">
                    {on.length ? on.map((l) => <p key={l.id} className="num truncate"><span className="font-medium">{l.number}</span> <span className="text-ink-3">on v{a.releases.find((r) => r.id === l.releaseId)!.version}</span></p>) : <p className="text-ink-3">{a.releases.length ? 'Not on a number' : 'Never released'}</p>}
                  </div>
                  <div className="col-start-2 min-w-0 lg:col-start-auto">
                    <Status tone={d.tone}>{d.text}</Status>
                    <p className="text-sm text-ink-3">Edited {ago(a.draftUpdatedAt)}</p>
                  </div>
                  <ChevronRight size={16} className="col-start-3 row-start-1 text-ink-3 lg:col-start-auto" aria-hidden />
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </>
  );
}

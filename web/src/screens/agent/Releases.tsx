import { Cable, Code, Ellipsis, Pencil } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { toast } from 'sonner';
import { draftState, useStore } from '@/app/store';
import { summarise } from '@/domain/gate';
import { diffSpecs, toYaml } from '@/domain/spec';
import type { Release } from '@/domain/types';
import { btn, Button, Empty, Menu, Modal, plural, Status, when } from '@/ui/kit';
import { useAgent } from './AgentLayout';
import { ChangeList, ConfigModal } from './Setup';

export function Releases() {
  const agent = useAgent();
  const go = useNavigate();
  const { lines, calls, restoreToDraft } = useStore();
  const [config, setConfig] = useState<Release | null>(null);
  const [restore, setRestore] = useState<Release | null>(null);
  const copy = (r: Release) => { restoreToDraft(r.id); setRestore(null); toast(`Release ${r.version} copied to the draft`); go('../setup'); };

  if (!agent.releases.length)
    return <Empty title="No releases yet" action={<Link to="../gate" className={btn('primary')}>Go to the release gate</Link>}>A release is a tested, approved copy of the draft. It can’t be edited afterwards, so you always know what answered a call.</Empty>;

  return (
    <>
      <p className="mb-5 max-w-[64ch] text-ink-2">Approved releases never change. To roll back, connect a number to an earlier one. Calls already in progress finish on the release they started with.</p>
      <ol className="sheet-surface divide-y divide-line">
        {agent.releases.map((r, i) => {
          const on = lines.filter((l) => l.releaseId === r.id);
          const prev = agent.releases[i + 1];
          const changes = prev ? diffSpecs(prev.spec, r.spec) : [];
          const s = summarise(r.run);
          return (
            <li key={r.id} className="grid grid-cols-1 gap-x-6 gap-y-3 px-4 py-5 sm:grid-cols-[4rem_minmax(0,1fr)_auto] sm:px-6">
              <p className="num text-2xl font-semibold tracking-[-0.02em]">v{r.version}</p>
              <div className="min-w-0">
                <h2 className="text-lg font-semibold">{r.note}</h2>
                <p className="text-ink-2">Approved by {r.approvedBy}, {when(r.approvedAt)}</p>
                <div className="mt-1.5 flex flex-wrap gap-x-5 gap-y-1">
                  <Status tone="good">{s.hard.length} of {s.hard.length} hard checks passed</Status>
                  <span className="num text-sm text-ink-2">{plural(calls.filter((c) => c.releaseId === r.id).length, 'logged call')}</span>
                </div>
                {on.map((l) => <p key={l.id} className="num mt-2 flex items-center gap-2 font-medium"><i className="lamp ring-1 ring-ink/15" />Answering {l.number}</p>)}
                {changes.length > 0 && <details className="mt-3"><summary className="link w-fit list-none text-sm [&::-webkit-details-marker]:hidden">{plural(changes.length, 'change')} from release {prev.version}</summary><div className="mt-1"><ChangeList changes={changes} /></div></details>}
              </div>
              <div className="flex items-start gap-2">
                {!on.length && <Link to={`/app/numbers?release=${r.id}`} className={btn(i === 0 ? 'primary' : 'secondary')}><Cable />{i === 0 ? 'Connect' : 'Roll back to this'}</Link>}
                <Menu trigger={<Button aria-label={`More for release ${r.version}`} className="btn-icon"><Ellipsis /></Button>} items={[{ label: 'View config', icon: <Code />, onSelect: () => setConfig(r) }, { label: 'Start a draft from this', icon: <Pencil />, onSelect: () => (draftState(agent) === 'released' ? copy(r) : setRestore(r)) }]} />
              </div>
            </li>
          );
        })}
      </ol>
      {config && <ConfigModal open onOpenChange={(o) => !o && setConfig(null)} title={`${agent.name} release ${config.version}`} text={toYaml(agent.name, config.version, config.spec)} />}
      <Modal open={!!restore} onOpenChange={(o) => !o && setRestore(null)} title="Replace the current draft?" description={`Your unreleased changes will be replaced by a copy of release ${restore?.version}.`} footer={<><Button onClick={() => setRestore(null)}>Keep my draft</Button><Button variant="danger" onClick={() => copy(restore!)}>Replace draft</Button></>} />
    </>
  );
}

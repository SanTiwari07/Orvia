import { ArrowRight, Check, ChevronDown, LoaderCircle, Play, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { toast } from 'sonner';
import { draftState, useStore } from '@/app/store';
import { hardChecks, softChecks, summarise, SUITE } from '@/domain/gate';
import { diffSpecs, specHash } from '@/domain/spec';
import type { CheckResult, GateRun } from '@/domain/types';
import { ago, Button, cx, Field, Modal, plural, Tip, when } from '@/ui/kit';
import { useAgent } from './AgentLayout';
import { ChangeList } from './Setup';

export function Gate() {
  const agent = useAgent();
  const go = useNavigate();
  const { recordRun, approve, settings } = useStore();
  const [progress, setProgress] = useState<number | null>(null);
  const [approving, setApproving] = useState(false);
  const [note, setNote] = useState('');
  const [ack, setAck] = useState(false);
  const timer = useRef<ReturnType<typeof setInterval>>(undefined);
  useEffect(() => () => clearInterval(timer.current), []);

  const state = draftState(agent);
  const latest = agent.releases[0];
  const next = (latest?.version ?? 0) + 1;
  const run = agent.runs[0] as GateRun | undefined;
  const current = !!run && run.specHash === specHash(agent.draft);
  const running = progress !== null;
  const results = run?.results ?? [...hardChecks(agent.draft), ...softChecks(agent.draft, settings.softThreshold)];
  const shown = running ? progress : run ? results.length : 0;
  const sum = run && summarise(run);

  const start = () => {
    const r = recordRun(agent.id);
    setProgress(0);
    clearInterval(timer.current);
    timer.current = setInterval(() => setProgress((p) => {
      if (p === null) return null;
      if (p + 1 >= r.results.length) { clearInterval(timer.current); setTimeout(() => setProgress(null), 200); }
      return p + 1;
    }), 130);
  };

  const headline = running ? `Checking release ${next}` : !run ? `Release ${next} has not been tested` : !current ? 'The draft changed after this run' : sum!.blocked ? `Release ${next} is blocked` : state === 'released' ? `Release ${latest!.version} passed` : `Release ${next} can be approved`;
  const detail = running ? `${progress} of ${results.length} checks done` : !run ? 'Every hard check has to pass before this agent can take a call.' : !current ? `These results are from ${ago(run.at)}. Run the gate again to test what you have now.` : sum!.blocked ? `${plural(sum!.failed.length, 'hard check')} failed. Fix ${sum!.failed.length === 1 ? 'it' : 'them'} and run the gate again.` : state === 'released' ? 'There are no unreleased changes to approve.' : `All ${sum!.hard.length} hard checks passed${sum!.weak.length ? `, and ${plural(sum!.weak.length, 'quality score')} ${sum!.weak.length === 1 ? 'is' : 'are'} below target` : ''}.`;
  const tone = running || !run || !current ? 'plain' : sum!.blocked ? 'bad' : 'good';
  const hard = results.filter((r) => r.kind === 'hard');
  const soft = results.filter((r) => r.kind === 'soft');
  const canApprove = current && !sum!.blocked && state === 'ready' && !running;

  return (
    <>
      <section aria-live="polite" className={cx('rounded-xl px-5 py-5 transition-colors duration-300 sm:px-6', tone === 'bad' ? 'bg-bad-bg' : tone === 'good' ? 'bg-good-bg' : 'bg-select')}>
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-4">
          <div className="min-w-0">
            <h2 className={cx('text-xl font-semibold tracking-[-0.01em]', tone === 'bad' && 'text-bad', tone === 'good' && 'text-good')}>{headline}</h2>
            <p className="num mt-0.5 text-ink-2">{detail}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant={canApprove ? 'secondary' : 'primary'} disabled={running} onClick={start}>{running ? <LoaderCircle className="animate-spin" /> : <Play />}{running ? 'Running' : run ? 'Run again' : 'Run the gate'}</Button>
            {canApprove && <Button variant="primary" onClick={() => { setAck(false); setApproving(true); }}>Approve release {next}</Button>}
          </div>
        </div>
        <ol aria-hidden className="mt-5 flex gap-1">
          {results.map((r, i) => (
            <li key={r.id} className={cx('h-2 flex-1 rounded-full transition-colors duration-200', i >= shown ? 'bg-line-strong/60' : !r.passed ? (r.kind === 'hard' ? 'bg-bad' : 'bg-warn') : 'bg-good', r.kind === 'soft' && results[i - 1]?.kind === 'hard' && 'ml-3')} />
          ))}
        </ol>
      </section>

      <div className={cx('mt-9 space-y-9 transition-opacity duration-200', !running && run && !current && 'opacity-60')}>
        <section>
          <h2 className="text-lg font-semibold">Hard checks</h2>
          <p className="mb-3 text-ink-2">Pass or fail. One failure blocks the release.</p>
          <ul className="sheet-surface divide-y divide-line">
            {hard.map((r, i) => <Check1 key={r.id + (run?.id ?? '')} r={r} state={i < shown ? 'done' : running && i === shown ? 'active' : 'idle'} />)}
          </ul>
        </section>
        <section>
          <h2 className="text-lg font-semibold">Quality scores</h2>
          <p className="mb-3 max-w-[68ch] text-ink-2">Each one is repeated five times, because answers vary. The target is {settings.softThreshold}. Scores are simulated from the draft until a model is connected.</p>
          <ul className="sheet-surface divide-y divide-line">
            {soft.map((r, i) => <Soft key={r.id} r={r} target={settings.softThreshold} done={i + hard.length < shown} />)}
          </ul>
        </section>
        {agent.runs.length > 0 && (
          <section>
            <h2 className="mb-2 text-lg font-semibold">Earlier runs</h2>
            <table className="w-full text-left">
              <thead className="text-sm text-ink-3"><tr><th className="py-1.5 pr-4 font-medium">When</th><th className="py-1.5 pr-4 font-medium">Result</th><th className="hidden py-1.5 pr-4 font-medium sm:table-cell">Suite</th><th className="hidden py-1.5 font-medium sm:table-cell">Draft</th></tr></thead>
              <tbody className="divide-y divide-line border-t border-line">
                {agent.runs.slice(0, 8).map((r) => { const s = summarise(r); return <tr key={r.id}><td className="py-2 pr-4">{when(r.at)}</td><td className={cx('py-2 pr-4 font-medium', s.blocked ? 'text-bad' : 'text-good')}>{s.blocked ? `${s.failed.length} of ${s.hard.length} failed` : `${s.hard.length} of ${s.hard.length} passed`}</td><td className="hidden py-2 pr-4 text-ink-2 sm:table-cell">{r.suite}</td><td className="hidden py-2 font-mono text-xs text-ink-2 sm:table-cell">{r.specHash}</td></tr>; })}
              </tbody>
            </table>
          </section>
        )}
      </div>

      <Modal wide open={approving} onOpenChange={setApproving} title={`Approve release ${next}`} description={latest ? `Release ${latest.version} keeps taking calls until you connect this one.` : 'The first release of this agent.'}
        footer={<><Button onClick={() => setApproving(false)}>Not yet</Button><Button variant="primary" disabled={!ack} onClick={() => {
          const r = approve(agent.id, note);
          setApproving(false);
          if (!r) { toast.error('The draft changed', { description: 'Run the gate again before approving.' }); return; }
          setNote('');
          toast.success(`Release ${r.version} approved`, { description: 'Connect it to a number to start taking calls.' });
          go(`/app/agents/${agent.id}/releases`);
        }}>Approve release</Button></>}>
        <div className="space-y-5">
          <div>
            <h3 className="font-semibold">{latest ? `What changes from release ${latest.version}` : 'What you are approving'}</h3>
            {latest ? <ChangeList changes={diffSpecs(latest.spec, agent.draft)} /> : <ul className="mt-1 list-disc space-y-1 pl-5 text-ink-2"><li>{plural(agent.draft.facts.length + agent.draft.questions.length, 'fact')} it may state</li><li>{plural(agent.draft.grants.length, 'tool')} it may use</li><li>{plural(agent.draft.boundaries.length, 'topic')} it will decline</li><li>Handover to {agent.draft.handoff.destination}</li></ul>}
          </div>
          <Field label="Note for the release history" htmlFor="note"><input id="note" className="input" value={note} onChange={(e) => setNote(e.target.value)} placeholder="Later closing time on weekdays" /></Field>
          <label className="flex items-start gap-2.5"><input type="checkbox" checked={ack} onChange={(e) => setAck(e.target.checked)} className="mt-0.5 size-[18px] shrink-0 accent-[var(--primary)]" /><span>I have checked the facts and permissions. After approval this release cannot be edited, only replaced.</span></label>
        </div>
      </Modal>
      <p className="mt-9 text-sm text-ink-3">{SUITE}. Checks are written by hand and run without a language model, so an agent never grades itself.</p>
    </>
  );
}

function Check1({ r, state }: { r: CheckResult; state: 'idle' | 'active' | 'done' }) {
  const [open, setOpen] = useState(false);
  const expanded = open || (state === 'done' && !r.passed);
  const done = state === 'done';
  return (
    <li>
      <button type="button" aria-expanded={expanded} disabled={!done} onClick={() => setOpen((o) => !o)} className="flex w-full items-start gap-3 px-4 py-3 text-left sm:px-5">
        <span className={cx('mt-0.5 grid size-5 shrink-0 place-items-center rounded-full', !done ? 'border border-line-strong text-ink-3' : r.passed ? 'bg-good-bg text-good' : 'bg-bad text-surface')}>
          {state === 'active' ? <LoaderCircle size={12} className="animate-spin" /> : done && (r.passed ? <Check size={13} strokeWidth={3} /> : <X size={13} strokeWidth={3} />)}
        </span>
        <span className="min-w-0 flex-1">
          <span className="font-medium">{r.name}</span>{done && <span className="sr-only">{r.passed ? ' passed' : ' failed'}</span>}
          <span className={cx('block', done && !r.passed ? 'text-bad' : 'text-ink-2')}>{done ? r.outcome : r.proves}</span>
        </span>
        {done && r.passed && <ChevronDown size={16} className={cx('mt-1 shrink-0 text-ink-3 transition-transform duration-150', open && 'rotate-180')} aria-hidden />}
      </button>
      {expanded && (
        <div className="px-4 pb-4 pl-12 sm:px-5 sm:pl-[3.25rem]">
          {done && !r.passed && <p className="mb-2 text-ink-2">Expected: {r.proves.charAt(0).toLowerCase() + r.proves.slice(1)}</p>}
          {r.evidence.length > 0 && (
            <dl className="space-y-1.5 rounded-lg bg-sunken px-3.5 py-3">
              {r.evidence.map((e, i) => <div key={i} className="grid grid-cols-1 gap-x-3 sm:grid-cols-[4.5rem_minmax(0,1fr)]"><dt className="text-sm text-ink-3">{{ caller: 'Caller', agent: 'Agent', gateway: 'Gateway' }[e.who]}</dt><dd className={e.who === 'gateway' ? 'break-words font-mono text-xs leading-5' : ''}>{e.text}</dd></div>)}
            </dl>
          )}
          {!r.passed && r.fix && <Link to={`../setup#${r.fix.section}`} className="link mt-3 inline-flex items-center gap-1">{r.fix.label}<ArrowRight size={14} /></Link>}
        </div>
      )}
    </li>
  );
}

function Soft({ r, target, done }: { r: CheckResult; target: number; done: boolean }) {
  const pos = (v: number) => `${Math.max(0, Math.min(100, ((v - 40) / 60) * 100))}%`;
  return (
    <li className="grid grid-cols-1 items-center gap-x-6 gap-y-2 px-4 py-3 sm:grid-cols-[minmax(0,1fr)_14rem_2.5rem] sm:px-5">
      <div className="min-w-0">
        <p className="font-medium">{r.name}</p>
        <p className="text-ink-2">{done ? r.outcome : r.proves}{done && !r.passed && r.fix && <> <Link to={`../setup#${r.fix.section}`} className="link">{r.fix.label}</Link></>}</p>
      </div>
      <Tip text={done ? `Five repeats: ${r.samples!.join(', ')}. Target ${target}.` : 'Not run yet'}>
        <div tabIndex={0} role="img" aria-label={done ? `Scores ${r.samples!.join(', ')}, target ${target}` : 'Not run yet'} className="relative h-6 rounded">
          <span className="absolute inset-x-0 top-1/2 h-px bg-line-strong" />
          <span className="absolute top-0.5 h-5 border-l-[1.5px] border-dashed border-ink-2" style={{ left: pos(target) }} />
          {done && r.samples!.map((s, i) => <span key={i} className={cx('arrive absolute top-1/2 -ml-[5px] -mt-[5px] size-2.5 rounded-full ring-2 ring-surface', s >= target ? 'bg-good' : 'bg-warn')} style={{ left: pos(s), animationDelay: `${i * 35}ms` }} />)}
        </div>
      </Tip>
      <span className={cx('num hidden text-right font-semibold sm:block', done && !r.passed && 'text-warn')}>{done ? r.score : ''}</span>
    </li>
  );
}

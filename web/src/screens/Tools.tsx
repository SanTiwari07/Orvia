import { Check, Minus, X } from 'lucide-react';
import { useMemo, useState } from 'react';
import { Link } from 'react-router';
import { useStore } from '@/app/store';
import { authorize } from '@/domain/gateway';
import { EFFECT_LABEL, REGISTRY, toolById } from '@/domain/registry';
import { cx, Field, PageHeader, Pick, Plug, Toggle } from '@/ui/kit';

export function Tools() {
  const { agents } = useStore();
  return (
    <>
      <PageHeader title="Tools" lead="Everything an agent could ever do. Agents pick from this list. They can’t add to it, and neither can the model." />
      <div className="sheet-surface divide-y divide-line">
        {REGISTRY.map((t) => {
          const users = agents.filter((a) => a.draft.grants.some((g) => g.toolId === t.id));
          return (
            <div key={t.id} className="grid grid-cols-1 gap-x-6 gap-y-2 px-4 py-4 sm:px-5 lg:grid-cols-[minmax(0,1.3fr)_9rem_minmax(0,1fr)_minmax(0,1fr)]">
              <div><h2 className="font-semibold">{t.name}</h2><p className="text-ink-2">{t.summary}</p></div>
              <p className={cx(t.effect === 'read' ? 'text-ink-2' : 'font-medium')}>{EFFECT_LABEL[t.effect]}{t.privateData && <span className="block text-sm font-normal text-ink-3">Private records</span>}</p>
              <p className="text-ink-2">{t.args.length ? `Needs ${t.args.map((a) => a.label.toLowerCase()).join(', ')}` : 'Needs nothing extra'}</p>
              <div className="flex flex-wrap content-start gap-x-4 gap-y-1">{users.length ? users.map((a) => <Link key={a.id} to={`/app/agents/${a.id}/setup#tools`} className="inline-flex items-center gap-1.5 rounded hover:underline"><Plug cord={a.cord} size={14} />{a.name}</Link>) : <span className="text-ink-3">Not used</span>}</div>
            </div>
          );
        })}
      </div>
      {agents.length > 0 && <Probe />}
    </>
  );
}

function Probe() {
  const { agents } = useStore();
  const [agentId, setAgent] = useState(agents[0].id);
  const [toolId, setTool] = useState(REGISTRY[1].id);
  const [flags, setFlags] = useState({ confirmed: false, verified: false, changed: false, repeat: false });
  const agent = agents.find((a) => a.id === agentId) ?? agents[0];
  const result = useMemo(() => {
    const tool = toolById(toolId)!;
    const args = Object.fromEntries(tool.args.map((a) => [a.id, a.options?.[0] ?? a.example ?? 'test']));
    const receipts = new Map<string, string>(flags.repeat ? [['probe', 'first request succeeded']] : []);
    return authorize(agent.releases[0]?.spec ?? agent.draft, { toolId, args, confirmed: flags.confirmed, verified: flags.verified, key: 'probe', revision: 1, currentRevision: flags.changed ? 2 : 1 }, receipts);
  }, [agent, toolId, flags]);
  const ok = result.outcome === 'ok';
  const row = (k: keyof typeof flags, label: string) => <label className="flex items-center justify-between gap-4 py-2.5"><span>{label}</span><Toggle label={label} checked={flags[k]} onChange={(v) => setFlags((f) => ({ ...f, [k]: v }))} /></label>;
  return (
    <section className="mt-12">
      <h2 className="text-xl font-semibold tracking-[-0.01em]">Test the gateway</h2>
      <p className="mb-5 mt-0.5 max-w-[62ch] text-ink-2">The model only asks. The gateway decides, in this order, and stops at the first problem.</p>
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Field label="Agent" htmlFor="p-agent"><Pick id="p-agent" label="Agent" value={agent.id} onChange={setAgent} options={agents.map((a) => ({ value: a.id, label: a.releases[0] ? `${a.name} v${a.releases[0].version}` : `${a.name} draft` }))} /></Field>
            <Field label="Asks to use" htmlFor="p-tool"><Pick id="p-tool" label="Tool" value={toolId} onChange={setTool} options={REGISTRY.map((t) => ({ value: t.id, label: t.name }))} /></Field>
          </div>
          <div className="divide-y divide-line border-y border-line">
            {row('confirmed', 'Caller said yes')}
            {row('verified', 'Caller is verified')}
            {row('changed', 'Caller changed their mind since')}
            {row('repeat', 'Same request was already done')}
          </div>
        </div>
        <div className="rounded-xl bg-panel p-5 text-panel-ink" aria-live="polite">
          <p className="flex items-center gap-2 text-lg font-semibold">{ok ? 'Allowed' : result.outcome === 'needs_confirmation' ? 'On hold' : 'Stopped'}</p>
          <p className="text-panel-ink-2">{ok ? 'The action runs once, and the agent reports the real result.' : `${result.detail}.`}</p>
          <ol className="mt-4 space-y-2">
            {result.steps.map((s) => (
              <li key={s.label} className={cx('grid grid-cols-[1.25rem_8rem_minmax(0,1fr)] items-start gap-2', s.state === 'skip' && 'opacity-80')}>
                <span className={cx('mt-0.5 grid size-[18px] place-items-center rounded-full text-panel', s.state === 'pass' ? 'bg-[oklch(0.78_0.13_158)]' : s.state === 'fail' ? (result.outcome === 'needs_confirmation' ? 'bg-lamp' : 'bg-[oklch(0.76_0.14_30)]') : 'bg-panel-ink-2')}>{s.state === 'pass' ? <Check size={11} strokeWidth={3.5} /> : s.state === 'fail' ? <X size={11} strokeWidth={3.5} /> : <Minus size={11} strokeWidth={3.5} />}</span>
                <span className="font-medium">{s.label}</span><span className="text-panel-ink-2">{s.note}</span>
              </li>
            ))}
          </ol>
        </div>
      </div>
    </section>
  );
}

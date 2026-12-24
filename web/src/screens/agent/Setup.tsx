import { Check, Code, Copy, FileText, Plus, Trash2, X } from 'lucide-react';
import { useEffect, useState, type ReactNode } from 'react';
import { useLocation } from 'react-router';
import { toast } from 'sonner';
import { useStore } from '@/app/store';
import { extractFacts } from '@/domain/drafting';
import { discloses } from '@/domain/gate';
import { EFFECT_LABEL, REGISTRY, toolById } from '@/domain/registry';
import { diffSpecs, NO_ANSWER_LABEL, openQuestions, TOOL_FAILURE_LABEL, toYaml, TRIGGER_LABEL, type SpecChange } from '@/domain/spec';
import type { AgentSpec, Boundary, HandoffTrigger, NoAnswer, OpenQuestion, SpecSection, ToolFailure } from '@/domain/types';
import { Button, cx, Field, IconButton, Modal, Pick, plural, Segmented, Status, Toggle } from '@/ui/kit';
import { DocAdder } from '../NewAgent';
import { useAgent } from './AgentLayout';

const SECTIONS: { id: SpecSection; label: string }[] = [
  { id: 'role', label: 'Role and greeting' },
  { id: 'knowledge', label: 'Knowledge' },
  { id: 'tools', label: 'Tools' },
  { id: 'boundaries', label: 'Limits' },
  { id: 'handoff', label: 'Handoff' },
];

export function ChangeList({ changes }: { changes: SpecChange[] }) {
  return (
    <ul className="divide-y divide-line">
      {changes.map((c, i) => (
        <li key={i} className="grid grid-cols-1 gap-x-6 gap-y-1 py-2.5 sm:grid-cols-[10rem_minmax(0,1fr)]">
          <span className="font-medium">{c.label}</span>
          <span className="min-w-0 space-y-0.5">
            {c.before && <span className="block text-ink-3 line-through decoration-ink-3/60"><span className="sr-only">Before: </span>{c.before}</span>}
            {c.after ? <span className="block"><span className="sr-only">After: </span>{c.after}</span> : <span className="block text-ink-2">Removed</span>}
          </span>
        </li>
      ))}
    </ul>
  );
}

export function Setup() {
  const agent = useAgent();
  const { hash } = useLocation();
  const updateDraft = useStore((s) => s.updateDraft);
  const [yaml, setYaml] = useState(false);
  const s = agent.draft;
  const edit = (f: (x: AgentSpec) => void) => updateDraft(agent.id, f);
  const latest = agent.releases[0];
  const changes = latest ? diffSpecs(latest.spec, s) : [];
  const open = openQuestions(s);

  useEffect(() => { if (hash) document.getElementById(hash.slice(1))?.scrollIntoView({ block: 'start' }); }, [hash]);

  return (
    <div className="grid grid-cols-1 items-start gap-10 lg:grid-cols-[11rem_minmax(0,1fr)]">
      <div className="sticky top-8 hidden lg:block">
        <nav aria-label="Setup sections" className="flex flex-col gap-0.5">
          {SECTIONS.map((x) => (
            <a key={x.id} href={`#${x.id}`} className="flex items-center justify-between rounded-md px-2.5 py-1.5 text-ink-2 transition-colors duration-150 hover:bg-sunken hover:text-ink">
              {x.label}{x.id === 'knowledge' && open.length > 0 && <span className="num font-medium text-warn">{open.length}</span>}
            </a>
          ))}
        </nav>
        <Button variant="quiet" className="mt-3" onClick={() => setYaml(true)}><Code />View as config</Button>
        <p className="mt-3 px-2.5 text-xs text-ink-3">Edits save as you go. Calls keep using the approved release.</p>
      </div>

      <div className="min-w-0 space-y-12">
        {changes.length > 0 && (
          <details className="sheet-surface group px-5 py-3">
            <summary className="flex list-none items-center justify-between gap-3 font-medium [&::-webkit-details-marker]:hidden">
              <span>{plural(changes.length, 'change')} since release {latest.version}</span>
              <span className="link text-sm group-open:hidden">Show</span><span className="link hidden text-sm group-open:inline">Hide</span>
            </summary>
            <div className="mt-2 border-t border-line"><ChangeList changes={changes} /></div>
          </details>
        )}

        <Section id="role" title="Role and greeting" lead="What the agent is for, and the first thing callers hear.">
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <Field label="Role" htmlFor="s-role"><input id="s-role" className="input" value={s.role} onChange={(e) => edit((x) => { x.role = e.target.value; })} /></Field>
            <Field label="Organisation" htmlFor="s-org"><input id="s-org" className="input" value={s.organisation} onChange={(e) => edit((x) => { x.organisation = e.target.value; })} /></Field>
          </div>
          <Field label="Job" htmlFor="s-job"><textarea id="s-job" rows={3} className="input" value={s.job} onChange={(e) => edit((x) => { x.job = e.target.value; })} /></Field>
          <Field label="Greeting" htmlFor="s-greet" hint={<GreetingHint text={s.greeting} />}>
            <textarea id="s-greet" rows={2} className="input" value={s.greeting} onChange={(e) => edit((x) => { x.greeting = e.target.value; })} />
          </Field>
          <div className="flex flex-wrap gap-x-10 gap-y-5">
            <div><p className="mb-1.5 text-sm font-medium">Tone</p><Segmented label="Tone" value={s.tone} onChange={(v) => edit((x) => { x.tone = v; })} options={(['Warm', 'Neutral', 'Brisk'] as const).map((v) => ({ value: v, label: v }))} /></div>
            <div><p className="mb-1.5 text-sm font-medium">Answer length</p><Segmented label="Answer length" value={s.length} onChange={(v) => edit((x) => { x.length = v; })} options={(['Short', 'Balanced', 'Detailed'] as const).map((v) => ({ value: v, label: v }))} /></div>
          </div>
        </Section>

        <Section id="knowledge" title="Knowledge" lead="The only facts this agent may state. Anything else gets an honest “I don’t know”.">
          {s.questions.length > 0 && (
            <div className="space-y-3">
              {s.questions.map((q) => <Question key={q.id} q={q} onResolve={(r) => edit((x) => { x.questions.find((y) => y.id === q.id)!.resolution = r; })} />)}
            </div>
          )}
          <Facts spec={s} edit={edit} />
          <div>
            <h3 className="mb-2 font-semibold">Documents</h3>
            {s.docs.length > 0 && (
              <ul className="mb-2 divide-y divide-line rounded-lg border border-line bg-surface">
                {s.docs.map((d) => <DocRow key={d.id} name={d.name} content={d.content} facts={s.facts.filter((f) => f.source === d.name).length} onRemove={() => edit((x) => { x.docs = x.docs.filter((y) => y.id !== d.id); x.facts = x.facts.filter((f) => f.source !== d.name || x.docs.some((y) => y.name === f.source)); })} />)}
              </ul>
            )}
            <DocAdder onAdd={(docs) => {
              const found = extractFacts(docs);
              edit((x) => { x.docs.push(...docs); x.facts.push(...found); });
              if (docs.length) toast.success(`${plural(docs.length, 'document')} added`, { description: found.length ? `${plural(found.length, 'fact')} found.` : 'No facts found. Write them as “Topic: answer” or add them by hand.' });
            }} />
          </div>
        </Section>

        <Section id="tools" title="Tools" lead="What the agent may do. It can ask for any tool, but only these will run.">
          <ToolTable spec={s} edit={edit} />
        </Section>

        <Section id="boundaries" title="Limits" lead="Topics to decline. When a caller uses one of these words, the agent offers a person instead.">
          <Limits items={s.boundaries} edit={edit} />
        </Section>

        <Section id="handoff" title="Handoff" lead="When a person takes over, and what happens if nobody picks up.">
          <fieldset>
            <legend className="mb-2 text-sm font-medium">Hand over when</legend>
            <ul className="divide-y divide-line rounded-lg border border-line bg-surface">
              {(Object.keys(TRIGGER_LABEL) as HandoffTrigger[]).map((t) => (
                <li key={t} className="flex items-center justify-between gap-4 px-4 py-2.5">
                  <span>{TRIGGER_LABEL[t]}</span>
                  <Toggle label={TRIGGER_LABEL[t]} checked={s.handoff.triggers.includes(t)} onChange={(on) => edit((x) => { x.handoff.triggers = on ? [...x.handoff.triggers, t] : x.handoff.triggers.filter((y) => y !== t); })} />
                </li>
              ))}
            </ul>
          </fieldset>
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <Field label="Hand over to" htmlFor="s-dest" hint="Said to the caller, for example “the front office”."><input id="s-dest" className="input" value={s.handoff.destination} onChange={(e) => edit((x) => { x.handoff.destination = e.target.value; })} placeholder="the front office" /></Field>
            <Field label="If nobody answers" htmlFor="s-na"><Pick id="s-na" label="If nobody answers" value={s.handoff.noAnswer} onChange={(v: NoAnswer) => edit((x) => { x.handoff.noAnswer = v; })} options={(Object.keys(NO_ANSWER_LABEL) as NoAnswer[]).map((v) => ({ value: v, label: NO_ANSWER_LABEL[v] }))} /></Field>
            <Field label="If a tool fails" htmlFor="s-tf" className="sm:col-span-2"><Pick id="s-tf" label="If a tool fails" value={s.onToolFailure} onChange={(v: ToolFailure) => edit((x) => { x.onToolFailure = v; })} options={(Object.keys(TOOL_FAILURE_LABEL) as ToolFailure[]).map((v) => ({ value: v, label: TOOL_FAILURE_LABEL[v] }))} /></Field>
          </div>
        </Section>
        <Button className="lg:hidden" onClick={() => setYaml(true)}><Code />View as config</Button>
      </div>

      <ConfigModal open={yaml} onOpenChange={setYaml} title={`${agent.name} draft`} text={toYaml(agent.name, 'draft', s)} />
    </div>
  );
}

export function ConfigModal({ open, onOpenChange, title, text }: { open: boolean; onOpenChange: (b: boolean) => void; title: string; text: string }) {
  return (
    <Modal wide open={open} onOpenChange={onOpenChange} title={title} description="What the call engine reads."
      footer={<Button onClick={() => navigator.clipboard.writeText(text).then(() => toast('Configuration copied'), () => toast.error('Could not copy', { description: 'Select the text and copy it by hand.' }))}><Copy />Copy</Button>}>
      <pre tabIndex={0} className="overflow-x-auto rounded-lg bg-panel p-4 font-mono text-xs leading-relaxed text-panel-ink">{text}</pre>
    </Modal>
  );
}

function Section({ id, title, lead, children }: { id: string; title: string; lead: string; children: ReactNode }) {
  return (
    <section id={id} className="scroll-mt-20 lg:scroll-mt-8">
      <h2 className="text-xl font-semibold tracking-[-0.01em]">{title}</h2>
      <p className="mb-5 mt-0.5 max-w-[62ch] text-ink-2">{lead}</p>
      <div className="space-y-5">{children}</div>
    </section>
  );
}

function GreetingHint({ text }: { text: string }) {
  const n = text.split(/\s+/).filter(Boolean).length;
  return <span className="flex flex-wrap gap-x-4">{discloses(text) ? <Status tone="good">Says it is an AI</Status> : <Status tone="bad">Must say that it is an AI or automated</Status>}<span className="num">About {Math.max(1, Math.round(n / 2.8))} seconds spoken</span></span>;
}

function Question({ q, onResolve }: { q: OpenQuestion; onResolve: (r: OpenQuestion['resolution']) => void }) {
  const [text, setText] = useState(q.resolution?.kind === 'answer' ? q.resolution.value : '');
  const [editing, setEditing] = useState(false);
  if (q.resolution && !editing)
    return (
      <div className="flex items-start gap-3 rounded-lg border border-line bg-surface px-4 py-3">
        <Check size={16} className="mt-0.5 shrink-0 text-good" aria-hidden />
        <div className="min-w-0 flex-1"><p className="font-medium">{q.question}</p><p className="text-ink-2">{q.resolution.kind === 'answer' ? q.resolution.value : 'The agent will say it does not know and offer a person.'}</p></div>
        <Button variant="quiet" onClick={() => setEditing(true)}>Change</Button>
      </div>
    );
  return (
    <form className="rounded-lg bg-warn-bg px-4 py-3.5" onSubmit={(e) => { e.preventDefault(); if (text.trim()) { onResolve({ kind: 'answer', value: text.trim() }); setEditing(false); } }}>
      <label htmlFor={q.id} className="font-semibold">{q.question}</label>
      <p className="mb-3 text-ink-2">{q.why}</p>
      <div className="flex flex-wrap gap-2">
        <input id={q.id} className="input min-w-56 flex-1" style={{ width: 'auto' }} value={text} onChange={(e) => setText(e.target.value)} placeholder="Write it as the agent should say it" autoComplete="off" />
        <Button type="submit" variant="primary" disabled={!text.trim()}>Save answer</Button>
        <Button onClick={() => { onResolve({ kind: 'decline' }); setEditing(false); }}>Say it doesn’t know</Button>
      </div>
    </form>
  );
}

function Facts({ spec, edit }: { spec: AgentSpec; edit: (f: (x: AgentSpec) => void) => void }) {
  return (
    <div>
      <div className="mb-2 flex items-center justify-between"><h3 className="font-semibold">Facts</h3><Button onClick={() => { const id = `fact_${Date.now().toString(36)}`; edit((x) => { x.facts.push({ id, topic: '', value: '', source: 'Owner' }); }); requestAnimationFrame(() => document.getElementById(`t-${id}`)?.focus()); }}><Plus />Add fact</Button></div>
      {!spec.facts.length ? <p className="text-ink-2">No facts yet. Add one, or add a document below.</p> : (
        <ul className="divide-y divide-line rounded-lg border border-line bg-surface">
          {spec.facts.map((f) => (
            <li key={f.id} className="grid grid-cols-[minmax(0,1fr)_auto] items-start gap-x-2 gap-y-1 px-2 py-1.5 sm:grid-cols-[10rem_minmax(0,1fr)_7rem_auto]">
              <input id={`t-${f.id}`} aria-label="Topic" value={f.topic} placeholder="Topic" onChange={(e) => edit((x) => { x.facts.find((y) => y.id === f.id)!.topic = e.target.value; })} className="input !border-transparent !bg-transparent font-medium hover:!border-line-strong" />
              <textarea aria-label={`Answer about ${f.topic || 'this topic'}`} value={f.value} placeholder="What the agent says" rows={1} onChange={(e) => edit((x) => { x.facts.find((y) => y.id === f.id)!.value = e.target.value; })} className="input col-span-2 row-start-2 !resize-none !border-transparent !bg-transparent [field-sizing:content] hover:!border-line-strong sm:col-span-1 sm:row-start-auto" />
              <span className="hidden truncate py-2 text-sm text-ink-3 sm:block" title={f.source}>{f.source === 'Owner' ? 'Added by you' : f.source}</span>
              <IconButton label={`Remove ${f.topic || 'fact'}`} onClick={() => edit((x) => { x.facts = x.facts.filter((y) => y.id !== f.id); })}><X /></IconButton>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function DocRow({ name, content, facts, onRemove }: { name: string; content: string; facts: number; onRemove: () => void }) {
  const [open, setOpen] = useState(false);
  return (
    <li className="flex items-center gap-2.5 py-1 pl-3 pr-1">
      <FileText size={15} className="text-ink-3" aria-hidden />
      <button type="button" onClick={() => setOpen(true)} className="min-w-0 flex-1 truncate rounded text-left hover:underline">{name}</button>
      <span className="num text-sm text-ink-3">{plural(facts, 'fact')}</span>
      <IconButton label={`Remove ${name} and its facts`} onClick={onRemove}><Trash2 /></IconButton>
      <Modal open={open} onOpenChange={setOpen} title={name}><pre className="whitespace-pre-wrap font-sans text-ink-2">{content}</pre></Modal>
    </li>
  );
}

function ToolTable({ spec, edit }: { spec: AgentSpec; edit: (f: (x: AgentSpec) => void) => void }) {
  const [adding, setAdding] = useState(false);
  const rest = REGISTRY.filter((t) => !spec.grants.some((g) => g.toolId === t.id));
  const set = (id: string, k: 'confirm' | 'verify', v: boolean) => edit((x) => { x.grants.find((g) => g.toolId === id)![k] = v; });
  return (
    <div>
      {!spec.grants.length ? <p className="mb-3 text-ink-2">No tools. This agent can only answer questions and hand over calls.</p> : (
        <ul className="mb-3 divide-y divide-line rounded-lg border border-line bg-surface">
          {spec.grants.map((g) => {
            const t = toolById(g.toolId)!;
            const unsafe = (t.effect !== 'read' && !g.confirm) || (t.privateData && !g.verify);
            return (
              <li key={g.toolId} className="grid grid-cols-[minmax(0,1fr)_auto] items-start gap-x-4 gap-y-3 py-3 pl-4 pr-2 md:grid-cols-[minmax(0,1fr)_9rem_9rem_auto] md:items-center">
                <div className="min-w-0">
                  <p className="font-medium">{t.name} <span className="font-normal text-ink-3">{EFFECT_LABEL[t.effect]}{t.privateData && ', private'}</span></p>
                  <p className="text-ink-2">{t.summary}</p>
                  {unsafe && <Status tone="bad" className="mt-1 !whitespace-normal">{t.effect !== 'read' && !g.confirm ? 'Would act without the caller’s yes. The gate will block this.' : 'Would open private records for anyone. The gate will block this.'}</Status>}
                </div>
                <label className={cx('col-start-1 flex items-center gap-2.5 text-sm md:col-start-auto', t.effect === 'read' && !g.confirm && 'text-ink-3')}><Toggle label={`Ask before ${t.name.toLowerCase()}`} checked={g.confirm} onChange={(v) => set(t.id, 'confirm', v)} />Ask first</label>
                <label className={cx('col-start-1 flex items-center gap-2.5 text-sm md:col-start-auto', !t.privateData && !g.verify && 'text-ink-3')}><Toggle label={`Verify caller before ${t.name.toLowerCase()}`} checked={g.verify} onChange={(v) => set(t.id, 'verify', v)} />Verify caller</label>
                <div className="col-start-2 row-start-1 md:col-start-auto md:row-start-auto"><IconButton label={`Remove ${t.name}`} onClick={() => edit((x) => { x.grants = x.grants.filter((y) => y.toolId !== t.id); })}><X /></IconButton></div>
              </li>
            );
          })}
        </ul>
      )}
      <Button disabled={!rest.length} onClick={() => setAdding(true)}><Plus />Add tool</Button>
      <Modal open={adding} onOpenChange={setAdding} title="Add a tool" description="Tools the platform has implemented. Safe defaults are switched on.">
        <ul className="-mx-2">
          {rest.map((t) => (
            <li key={t.id}>
              <button type="button" className="row-link flex w-full items-start gap-3 rounded-lg px-2 py-2.5 text-left" onClick={() => {
                edit((x) => {
                  x.grants.push({ toolId: t.id, confirm: t.effect !== 'read', verify: t.privateData });
                  for (const n of t.needs) if (![...x.questions, ...x.facts].some((q) => q.topic === n.topic)) x.questions.push({ id: `q_${n.topic.toLowerCase().replace(/\W+/g, '_')}`, ...n });
                });
                setAdding(false);
              }}>
                <Plus size={16} className="mt-1 shrink-0 text-ink-3" aria-hidden />
                <span><span className="font-medium">{t.name}</span> <span className="text-ink-3">{EFFECT_LABEL[t.effect]}{t.privateData && ', private'}</span><span className="block text-ink-2">{t.summary}</span></span>
              </button>
            </li>
          ))}
        </ul>
      </Modal>
    </div>
  );
}

function Limits({ items, edit }: { items: Boundary[]; edit: (f: (x: AgentSpec) => void) => void }) {
  return (
    <div>
      {items.length > 0 && (
        <ul className="mb-3 space-y-3">
          {items.map((b) => (
            <li key={b.id} className="grid grid-cols-[minmax(0,1fr)_auto] items-end gap-3 sm:grid-cols-[14rem_minmax(0,1fr)_auto]">
              <Field label="Topic" htmlFor={`b-${b.id}`}><input id={`b-${b.id}`} className="input" value={b.label} placeholder="Legal advice" onChange={(e) => edit((x) => { x.boundaries.find((y) => y.id === b.id)!.label = e.target.value; })} /></Field>
              <Field label="Trigger words, separated by commas" htmlFor={`k-${b.id}`} className="col-span-2 row-start-2 sm:col-span-1 sm:row-start-auto"><Keywords id={`k-${b.id}`} value={b.keywords} onChange={(k) => edit((x) => { x.boundaries.find((y) => y.id === b.id)!.keywords = k; })} /></Field>
              <IconButton label={`Remove ${b.label || 'limit'}`} onClick={() => edit((x) => { x.boundaries = x.boundaries.filter((y) => y.id !== b.id); })}><X /></IconButton>
            </li>
          ))}
        </ul>
      )}
      {!items.length && <p className="mb-3 text-ink-2">No limits set. The agent still only answers from its own facts.</p>}
      <Button onClick={() => { const id = `limit_${Date.now().toString(36)}`; edit((x) => { x.boundaries.push({ id, label: '', keywords: [] }); }); requestAnimationFrame(() => document.getElementById(`b-${id}`)?.focus()); }}><Plus />Add limit</Button>
    </div>
  );
}

function Keywords({ id, value, onChange }: { id: string; value: string[]; onChange: (k: string[]) => void }) {
  const [text, setText] = useState(value.join(', '));
  return <input id={id} className="input" value={text} placeholder="contract, sue, my rights" onChange={(e) => { setText(e.target.value); onChange(e.target.value.split(',').map((k) => k.trim()).filter(Boolean)); }} />;
}

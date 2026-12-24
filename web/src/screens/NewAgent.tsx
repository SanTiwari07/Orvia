import { FileText, Plus, Trash2, Upload } from 'lucide-react';
import { useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router';
import { toast } from 'sonner';
import { useStore } from '@/app/store';
import { draftSpec } from '@/domain/drafting';
import { toolById } from '@/domain/registry';
import type { KnowledgeDoc } from '@/domain/types';
import { Button, cx, Field, IconButton, Modal, PageHeader, plural } from '@/ui/kit';

const EXAMPLES = [
  { label: 'Appointments', name: 'Bookings line', org: 'Fern & Co', job: 'Answer calls for the studio, explain services and prices, check open times, book appointments, and pass complaints to the manager.', doc: 'Opening hours: Tuesday to Saturday, 9 until 6\nAddress: 4 Linden Row\nPrices: A first consultation is free' },
  { label: 'Orders and delivery', name: 'Delivery desk', org: 'Harrow Supply', job: 'Help customers track an order, explain delivery, and open a ticket when something is damaged. Refund decisions go to a person.', doc: 'Opening hours: Weekdays, 8 until 6\nDelivery times: Two working days for stocked items' },
  { label: 'Fault reporting', name: 'Maintenance line', org: 'Quayside Homes', job: 'Take calls from residents, report faults to the repairs team, and offer a callback when nobody is free.', doc: 'Emergency repairs: Burst pipes and loss of heating are attended the same day' },
];

let n = 0;
const newDoc = (name: string, content: string): KnowledgeDoc => ({ id: `doc_${Date.now().toString(36)}_${n++}`, name, content });

export async function readFiles(files: FileList | File[]): Promise<KnowledgeDoc[]> {
  const out: KnowledgeDoc[] = [];
  for (const f of Array.from(files)) {
    if (!/\.(txt|md|csv)$/i.test(f.name)) { toast.error(`${f.name} was not added`, { description: 'Use a .txt, .md or .csv file, or paste the text instead.' }); continue; }
    if (f.size > 200_000) { toast.error(`${f.name} was not added`, { description: 'Files can be up to 200 KB. Split it into smaller topics.' }); continue; }
    out.push(newDoc(f.name, await f.text()));
  }
  return out;
}

export function DocAdder({ onAdd }: { onAdd: (d: KnowledgeDoc[]) => void }) {
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const [paste, setPaste] = useState(false);
  const [title, setTitle] = useState('');
  const [text, setText] = useState('');
  return (
    <>
      <div
        onDragOver={(e) => { e.preventDefault(); setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={async (e) => { e.preventDefault(); setOver(false); onAdd(await readFiles(e.dataTransfer.files)); }}
        className={cx('flex flex-wrap items-center gap-x-3 gap-y-2 rounded-lg border border-dashed px-4 py-3 transition-colors duration-150', over ? 'border-primary bg-select' : 'border-line-strong')}
      >
        <p className="min-w-40 flex-1 text-ink-2">Drop text files here</p>
        <Button onClick={() => input.current?.click()}><Upload />Choose files</Button>
        <Button onClick={() => setPaste(true)}><Plus />Paste text</Button>
        <input ref={input} type="file" multiple accept=".txt,.md,.csv" className="hidden" onChange={async (e) => { if (e.target.files) onAdd(await readFiles(e.target.files)); e.target.value = ''; }} />
      </div>
      <Modal open={paste} onOpenChange={setPaste} title="Paste text" description="Lines like “Parking: behind the building” are read as facts."
        footer={<><Button onClick={() => setPaste(false)}>Cancel</Button><Button variant="primary" disabled={!text.trim()} onClick={() => { onAdd([newDoc(`${title.trim() || 'notes'}.md`.replace(/\.md\.md$/, '.md'), text)]); setPaste(false); setText(''); setTitle(''); }}>Add document</Button></>}>
        <div className="space-y-4">
          <Field label="Name" htmlFor="doc-name"><input id="doc-name" className="input" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="opening-hours" /></Field>
          <Field label="Text" htmlFor="doc-text"><textarea id="doc-text" rows={8} className="input" value={text} onChange={(e) => setText(e.target.value)} placeholder={'Opening hours: Weekdays, 9 until 5\nParking: Behind the building'} /></Field>
        </div>
      </Modal>
    </>
  );
}

export function NewAgent() {
  const go = useNavigate();
  const { createAgent, agents } = useStore();
  const [name, setName] = useState('');
  const [org, setOrg] = useState('');
  const [job, setJob] = useState('');
  const [docs, setDocs] = useState<KnowledgeDoc[]>([]);
  const [tried, setTried] = useState(false);
  const spec = useMemo(() => draftSpec({ name, organisation: org, job, docs }), [name, org, job, docs]);
  const started = job.trim().split(/\s+/).length >= 5;
  const errors = {
    name: !name.trim() ? 'Give the agent a name so you can find it later.' : agents.some((a) => a.name.toLowerCase() === name.trim().toLowerCase()) ? 'Another agent already has this name.' : '',
    job: !started ? 'Describe the job in at least one full sentence.' : '',
  };

  const submit = () => {
    setTried(true);
    if (errors.name || errors.job) { document.getElementById(errors.name ? 'name' : 'job')?.focus(); return; }
    const id = createAgent({ name, organisation: org, job, docs });
    toast.success(`${name.trim()} drafted`, { description: spec.questions.length ? `${plural(spec.questions.length, 'fact')} still missing.` : 'Review it, then run the release gate.' });
    go(`/app/agents/${id}/setup`);
  };

  return (
    <>
      <PageHeader title="Prepare an agent" lead="Describe the job as you would to a new colleague. The preview updates as you write." />
      <div className="grid grid-cols-1 items-start gap-8 lg:grid-cols-[minmax(0,1fr)_24rem]">
        <form className="space-y-6" onSubmit={(e) => { e.preventDefault(); submit(); }} noValidate>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm text-ink-2">Start from an example:</span>
            {EXAMPLES.map((x) => (
              <Button key={x.label} onClick={() => { setName(x.name); setOrg(x.org); setJob(x.job); setDocs([newDoc('basics.md', x.doc)]); setTried(false); }}>{x.label}</Button>
            ))}
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Field label="Agent name" htmlFor="name" error={tried ? errors.name : ''}><input id="name" className="input" value={name} aria-invalid={tried && !!errors.name} onChange={(e) => setName(e.target.value)} placeholder="Front desk" autoComplete="off" /></Field>
            <Field label="Who it answers for" htmlFor="org"><input id="org" className="input" value={org} onChange={(e) => setOrg(e.target.value)} placeholder="Your organisation" autoComplete="off" /></Field>
          </div>
          <Field label="The job" htmlFor="job" error={tried ? errors.job : ''} hint="Say what it should do, what it should never do, and when a person should take over.">
            <textarea id="job" rows={6} className="input" value={job} aria-invalid={tried && !!errors.job} onChange={(e) => setJob(e.target.value)} placeholder="Answer calls about…" />
          </Field>
          <div>
            <h2 className="mb-1.5 text-sm font-medium">What it should know</h2>
            {docs.length > 0 && (
              <ul className="mb-2 divide-y divide-line rounded-lg border border-line bg-surface">
                {docs.map((d) => (
                  <li key={d.id} className="flex items-center gap-2.5 py-1 pl-3 pr-1">
                    <FileText size={15} className="text-ink-3" aria-hidden /><span className="min-w-0 flex-1 truncate">{d.name}</span>
                    <span className="num text-sm text-ink-3">{plural(spec.facts.filter((f) => f.source === d.name).length, 'fact')}</span>
                    <IconButton label={`Remove ${d.name}`} onClick={() => setDocs(docs.filter((x) => x !== d))}><Trash2 /></IconButton>
                  </li>
                ))}
              </ul>
            )}
            <DocAdder onAdd={(d) => setDocs((x) => [...x, ...d])} />
          </div>
          <div className="flex flex-wrap items-center gap-3 border-t border-line pt-5">
            <Button type="submit" variant="primary">Create draft</Button>
            <p className="text-sm text-ink-3">Nothing goes live. You’ll review everything first.</p>
          </div>
        </form>

        <aside aria-label="Draft preview" aria-live="polite" className="rounded-xl bg-panel px-5 py-5 text-panel-ink lg:sticky lg:top-8">
          <h2 className="text-lg font-semibold">What the draft contains</h2>
          {!started ? (
            <p className="mt-1 text-panel-ink-2">Once you describe the job, you’ll see the duties, tools and gaps found in it. Nothing is made up: if it isn’t in your words or documents, it is listed as missing.</p>
          ) : (
            <dl className="mt-4 space-y-4">
              <Part title="Duties">{spec.duties.map((d) => <li key={d}>{d}</li>)}</Part>
              <Part title="Tools it would need" empty="None. It will only answer questions.">{spec.grants.map((g) => { const t = toolById(g.toolId)!; return <li key={g.toolId}>{t.name}<span className="text-panel-ink-2">{g.confirm ? ', asks first' : g.verify ? ', verifies the caller' : ''}</span></li>; })}</Part>
              <Part title="Facts found" empty="None yet. Add a document.">{spec.facts.map((f) => <li key={f.id}>{f.topic}</li>)}</Part>
              {spec.boundaries.length > 0 && <Part title="Limits">{spec.boundaries.map((b) => <li key={b.id}>No {b.label.toLowerCase()}</li>)}</Part>}
              <div>
                <dt className="flex items-center gap-2 text-sm font-semibold text-lamp">Missing</dt>
                <dd className="mt-1"><ul className="space-y-1">{spec.questions.map((q) => <li key={q.id}>{q.question}</li>)}<li>Who should calls be handed to?</li></ul></dd>
              </div>
            </dl>
          )}
          <p className="mt-5 border-t border-panel-line pt-3 text-xs text-panel-ink-2">Drafted in your browser with fixed rules. A language model can take over this step once the backend is connected.</p>
        </aside>
      </div>
    </>
  );
}

function Part({ title, children, empty }: { title: string; children: React.ReactNode[]; empty?: string }) {
  return <div><dt className="text-sm font-semibold text-panel-ink-2">{title}</dt><dd className="mt-1">{children.length ? <ul className="space-y-1">{children}</ul> : <p>{empty}</p>}</dd></div>;
}

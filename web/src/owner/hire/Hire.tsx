import { Check, ChevronLeft } from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import { api, useLoad, type ApiError } from '@/api';
import { brand } from '@/brand';
import type { Preview } from '@/call/CallScreen';
import { LoadError } from '@/ui/Shell';
import { Button, Field, Working, cx } from '@/ui/kit';
import { Arrive } from '@/ui/motion';
import type { Agent, Choices, Content, PhoneNumber } from '../agent';
import { OwnerShell } from '../OwnerShell';
import { IdCard } from './IdCard';
import { Choice, Part } from './parts';
import { Job, Knowledge, Limits, LiveStep, NumberStep, SafetyChecks, VoiceStep } from './steps';

const STEPS = ['Role', 'Job', 'Knowledge', 'Limits', 'Voice', 'Checks', 'Number', 'Go live'];

/** Where the owner is, and every step they have already reached. */
function Steps({ now, reached, go }: { now: number; reached: number; go: (n: number) => void }) {
  return (
    <nav aria-label="Hiring steps" className="mb-8">
      <p className="mb-2 font-medium text-ink-2 lg:hidden">Step {now} of 8: {STEPS[now - 1]}</p>
      <ol className="grid grid-cols-8 gap-1.5">
        {STEPS.map((s, i) => {
          const n = i + 1, open = n <= reached;
          return (
            <li key={s}>
              <button type="button" disabled={!open} aria-current={n === now ? 'step' : undefined} aria-label={`${s}${n < now ? ', done' : ''}`} onClick={() => go(n)} className={cx('group block w-full rounded-lg py-2 text-left', open ? 'text-ink' : 'cursor-not-allowed text-ink-3')}>
                <span aria-hidden className={cx('block h-1.5 rounded-full transition-colors duration-300', n === now ? 'bg-primary' : n < now ? 'bg-violet/55' : open ? 'bg-line-strong/50' : 'bg-line')} />
                <span className={cx('mt-2 flex items-center gap-1 text-sm max-lg:hidden', n === now ? 'font-semibold' : 'font-medium')}>{n < now && <Check size={13} strokeWidth={3} aria-hidden className="text-primary" />}{s}</span>
              </button>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

const ROLES = [
  { id: 'receptionist', title: 'Receptionist', name: 'Maya', text: 'Answers questions about hours, services and prices, and books appointments.' },
  { id: 'order support', title: 'Order support', name: 'Leo', text: 'Looks up orders and opens a ticket when something is wrong. It never promises a refund.' },
  { id: 'custom', title: 'Something else', name: '', text: 'You decide what it does. It can always take a message.' },
] as const;

/** Step 1, which makes the agent. After that, everything is kept on the server. */
export function NewAgent() {
  const navigate = useNavigate();
  const me = useLoad<{ business: string }>('owner', '/me');
  const [role, setRole] = useState<(typeof ROLES)[number]['id']>('receptionist');
  const [form, set] = useState({ name: 'Maya', title: '', greeting: '' });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [problem, setProblem] = useState('');
  const [busy, setBusy] = useState(false);
  const usual = `Hi, this is ${form.name.trim() || 'Maya'}, the AI assistant at ${me.data?.business ?? 'your business'}. How can I help?`;
  const title = role === 'custom' ? form.title : ROLES.find((r) => r.id === role)!.title;
  async function make() {
    setBusy(true); setErrors({}); setProblem('');
    try {
      const { id } = await api<{ id: number }>('owner', '/agents', { method: 'POST', body: { role, name: form.name, title: form.title, greeting: form.greeting } });
      navigate(`/agents/${id}/setup/2`, { replace: true });
    } catch (e) { setErrors((e as ApiError).fields); setProblem((e as ApiError).message); setBusy(false); }
  }
  return (
    <Frame title="Hire an agent" now={1} reached={1} go={() => {}} card={<IdCard name={form.name.trim()} role={title} />}
      foot={<Button variant="primary" disabled={busy} onClick={make}><Working busy={busy} doing="Saving">Continue</Working></Button>} back={<Link to="/agents" className="btn btn-quiet -ml-4"><ChevronLeft />All agents</Link>}>
      <Part title="What’s the job?">
        <fieldset className="grid gap-2.5"><legend className="sr-only">Role</legend>
          {ROLES.map((r) => <Choice key={r.id} type="radio" name="role" title={r.title} checked={role === r.id} onChange={() => { setRole(r.id); if (ROLES.some((x) => x.name === form.name)) set({ ...form, name: r.name }); }}>{r.text}</Choice>)}
        </fieldset>
        {role === 'custom' && <Field className="mt-4" label="What do you call this job?" htmlFor="title"><input id="title" maxLength={60} value={form.title} onChange={(e) => set({ ...form, title: e.target.value })} placeholder="Front desk" className="input" /></Field>}
      </Part>
      <Part title="Name and greeting">
        <div className="grid gap-5">
          <Field label="Name" htmlFor="name" error={errors.name}><input id="name" maxLength={40} value={form.name} onChange={(e) => set({ ...form, name: e.target.value })} aria-invalid={!!errors.name} className="input sm:max-w-72" /></Field>
          <Field label="How it answers the phone" htmlFor="greeting" error={errors.greeting} hint="It always says that it’s an AI assistant, whatever you write here.">
            <textarea id="greeting" rows={2} maxLength={300} value={form.greeting} onChange={(e) => set({ ...form, greeting: e.target.value })} placeholder={usual} className="input" />
          </Field>
        </div>
      </Part>
      {problem && <p role="alert" className="rounded-[14px] bg-bad-soft p-4">{problem}</p>}
    </Frame>
  );
}

function Frame({ title, now, reached, go, card, children, foot, back }: { title: string; now: number; reached: number; go: (n: number) => void; card: React.ReactNode; children: React.ReactNode; foot: React.ReactNode; back: React.ReactNode }) {
  const top = useRef<HTMLHeadingElement>(null);
  const first = useRef(true);
  useEffect(() => { if (first.current) first.current = false; else { window.scrollTo({ top: 0 }); top.current?.focus({ preventScroll: true }); } }, [now]);
  return (
    <OwnerShell>
      <title>{`${title}, ${brand.name}`}</title>
      <h1 ref={top} tabIndex={-1} className="mb-5 text-2xl font-bold tracking-[-0.025em] outline-none">{title}</h1>
      <Steps now={now} reached={reached} go={go} />
      <div className="grid items-start gap-x-12 gap-y-8 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="min-w-0">
          <Arrive key={now} rise={8}>{children}</Arrive>
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-5">{back}{foot}</div>
        </div>
        <aside className="lg:sticky lg:top-8 max-lg:order-first max-lg:hidden data-[live=true]:block!" data-live={now === 8}>{card}</aside>
      </div>
    </OwnerShell>
  );
}

/** Steps 2 to 8. Each one is saved before the next opens, so the owner can stop and come back. */
export function Setup() {
  const { id, step } = useParams();
  const navigate = useNavigate();
  const agent = useLoad<Agent>('owner', `/agents/${id}`);
  const choices = useLoad<Choices>('owner', '/hiring');
  const preview = useLoad<Preview>('owner', '/preview');
  const [content, setContent] = useState<Content>();
  const [text, setText] = useState<string>();
  const [problem, setProblem] = useState<{ message: string; list?: { said: string; why: string }[] }>();
  const [unsure, setUnsure] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [number, setNumber] = useState<PhoneNumber>();
  const [live, setLive] = useState<string>();
  const a = agent.data, reload = agent.reload;
  const now = Math.min(8, Math.max(2, Number(step) || a?.step || 2));

  const version = useRef<number>(undefined);
  useEffect(() => {
    if (!a) return;
    const same = version.current === a.version_id;
    version.current = a.version_id;
    setContent((c) => (c && same ? c : a.content));
  }, [a]);
  const go = useCallback((n: number) => { setProblem(undefined); navigate(n === 1 ? `/agents/${id}` : `/agents/${id}/setup/${n}`); }, [id, navigate]);
  const change = useCallback((c: Partial<Content>) => setContent((old) => old && { ...old, ...c }), []);
  const error = agent.error ?? choices.error;

  if (error || !a || !content || !choices.data) {
    return <OwnerShell><title>{`Hire an agent, ${brand.name}`}</title>{error ? <LoadError message={error} retry={() => { agent.reload(); choices.reload(); }} /> : <div aria-busy="true" aria-label="Loading" className="h-96 rounded-[16px] border border-line bg-canvas" />}</OwnerShell>;
  }
  const job = text ?? content.job_text;
  const props = { agent: a, choices: choices.data, content, change, reload };

  async function save(next: Content): Promise<void> {
    const clean = { ...next, services: next.services.filter((s) => s.name.trim()), facts: next.facts.filter((f) => f.topic.trim() && f.value.trim()) };
    if (JSON.stringify(clean) !== JSON.stringify(a!.content)) await api('owner', `/agents/${id}/versions`, { method: 'POST', body: clean });
  }
  async function onward() {
    setBusy(true); setProblem(undefined);
    try {
      if (now === 2) {
        await save({ ...content!, job_text: a!.content.job_text });
        const done = await api<{ agent: Agent; unsure: string[] }>('owner', `/agents/${id}/job`, { method: 'POST', body: { text: job } });
        setContent(done.agent.content); version.current = done.agent.version_id; setUnsure(done.unsure); setText(undefined);
      } else if (now < 6) await save(content!);
      await api('owner', `/agents/${id}/step`, { method: 'POST', body: { step: now + 1 } });
      reload();
      go(now + 1);
    } catch (e) { const x = e as ApiError; setProblem({ message: x.message, list: x.problems }); }
    setBusy(false);
  }
  const passed = ['passed', 'live', 'paused'].includes(a.status);
  const blocked = now === 6 ? !passed : now === 7 ? !(number ?? a.number) : false;
  const chosen = number ?? a.number ?? undefined;
  const shown = { ...a, content };

  return (
    <Frame title={`Hire ${content.name}`} now={now} reached={Math.max(a.step, now)} go={go}
      card={<IdCard agent={shown} name={content.name} role={content.role} choices={choices.data} live={live} />}
      back={<Button variant="quiet" className="-ml-4" onClick={() => go(now - 1)}><ChevronLeft />{now === 2 ? 'Overview' : STEPS[now - 2]}</Button>}
      foot={now < 8 && <span className="flex flex-wrap items-center justify-end gap-3">{blocked && <span className="text-sm text-ink-2">{now === 6 ? 'Every check has to pass first' : 'Choose a number first'}</span>}<Button variant="primary" disabled={busy || blocked || (now === 2 && !job.trim())} onClick={onward}><Working busy={busy} doing="Saving">{now < 6 ? 'Save and continue' : 'Continue'}</Working></Button></span>}>
      {problem && (
        <div role="alert" className="mb-6 rounded-[16px] bg-bad-soft p-5">
          <p className="font-semibold text-bad">{problem.message}</p>
          {problem.list && <ul className="mt-2 space-y-2">{problem.list.map((x) => <li key={x.said}><span className="font-medium">“{x.said}”</span> {x.why}</li>)}</ul>}
        </div>
      )}
      {now === 3 && unsure.length > 0 && <section className="mb-6 rounded-[16px] bg-canvas-soft p-5"><h3 className="font-semibold">Not sure where these belong</h3><p className="text-ink-2">They’re kept in the job description. Add them as a fact or a limit if callers need them.</p><ul className="mt-2 list-disc pl-5">{unsure.map((x) => <li key={x}>{x}</li>)}</ul></section>}
      {now === 2 && <Job {...props} text={job} setText={setText} preview={preview.data} />}
      {now === 3 && <Knowledge {...props} />}
      {now === 4 && <Limits {...props} />}
      {now === 5 && <VoiceStep {...props} />}
      {now === 6 && <SafetyChecks agent={a} reload={reload} goTo={go} />}
      {now === 7 && <NumberStep agent={a} chosen={chosen} choose={setNumber} />}
      {now === 8 && <LiveStep agent={a} number={chosen} live={live} done={(n) => { setLive(n); reload(); }} />}
    </Frame>
  );
}

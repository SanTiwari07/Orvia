import { CircleCheck, CircleX, LoaderCircle, Mic, Phone, Square } from 'lucide-react';
import { AnimatePresence } from 'motion/react';
import * as m from 'motion/react-m';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router';
import { toast } from 'sonner';
import { api, useLoad, type ApiError } from '@/api';
import { Button, Field, Pick, Status, Working, cx } from '@/ui/kit';
import { count } from '@/ui/when';
import type { Agent, Check, Checks, Choices, Content, PhoneNumber } from '../agent';
import { Dictation } from './dictate';
import { Choice, Lines, OpeningHours, Part, Services } from './parts';

export interface StepProps { agent: Agent; choices: Choices; content: Content; change: (c: Partial<Content>) => void; reload: () => void }

// 2. The job ----------------------------------------------------------------------------------------------

export function Job({ agent, choices, content, change, text, setText, preview }: StepProps & { text: string; setText: (t: string) => void; preview?: { dictation?: boolean; practice: boolean } }) {
  const [state, set] = useState<{ on: boolean; hearing: string; problem: string }>({ on: false, hearing: '', problem: '' });
  const line = useRef<Dictation>(undefined);
  const latest = useRef(text);
  latest.current = text;
  useEffect(() => () => line.current?.close(), []);

  async function speak() {
    if (state.on) return line.current?.finish();
    set({ on: true, hearing: '', problem: '' });
    line.current = new Dictation(agent.id, (w) => {
      if (w.said) setText(`${latest.current}${latest.current && !/\s$/.test(latest.current) ? ' ' : ''}${w.said}`.slice(0, 8000));
      set((s) => ({ on: w.listening ?? s.on, hearing: w.hearing ?? s.hearing, problem: w.ended ?? s.problem }));
    });
    try { await line.current.start(); } catch (e) { set({ on: false, hearing: '', problem: (e as ApiError).message }); }
  }

  return (
    <>
      <Part title={`What should ${content.name} do?`} lead="Say it the way you’d tell a new colleague: what to do, when you’re open, what things cost, and what it must never do.">
        <Field label="Job description" htmlFor="job" hint={`${text.length.toLocaleString('en-GB')} of 8,000 characters`}>
          <textarea id="job" rows={9} maxLength={8000} value={text} onChange={(e) => setText(e.target.value)} readOnly={state.on} placeholder={'Answer questions about our hours and book appointments.\nWe’re open Tuesday to Sunday, 10 am to 8 pm.\nA haircut is 400 rupees and takes 30 minutes.\nNever offer discounts.'} className="input min-h-56" />
        </Field>
        {preview?.dictation && (
          <div className="mt-3 flex min-h-12 flex-wrap items-center gap-x-4 gap-y-2">
            <Button onClick={speak} aria-pressed={state.on} variant={state.on ? 'primary' : 'secondary'}>{state.on ? <><Square />Stop listening</> : <><Mic />{text ? 'Speak again' : 'Speak instead'}</>}</Button>
            <p aria-live="polite" className="min-w-0 flex-1 text-ink-2">{state.on ? state.hearing || 'Listening. Speak normally, and correct the words afterwards.' : state.problem || (preview.practice ? 'Practice mode: whatever you say, the example job is written down.' : 'Your browser will ask to use the microphone. Nothing is recorded, and please use made-up details.')}</p>
          </div>
        )}
      </Part>
      <Part title={`What may ${content.name} do during a call?`} lead="It can only do what you select here. Anything else is refused by our own program, whatever a caller says.">
        <Actions choices={choices} content={content} change={change} />
      </Part>
      <Part title="Name and greeting">
        <div className="grid gap-5">
          <Field label="Name" htmlFor="name"><input id="name" maxLength={40} value={content.name} onChange={(e) => change({ name: e.target.value })} className="input sm:max-w-72" /></Field>
          <Field label="How it answers the phone" htmlFor="greeting" hint="It always says that it’s an AI assistant, whatever you write here."><textarea id="greeting" rows={2} maxLength={300} value={content.greeting} onChange={(e) => change({ greeting: e.target.value })} className="input" /></Field>
        </div>
      </Part>
    </>
  );
}

function Actions({ choices, content, change }: { choices: Choices; content: Content; change: (c: Partial<Content>) => void }) {
  return (
    <fieldset className="grid gap-2.5 sm:grid-cols-2">
      <legend className="sr-only">Allowed actions</legend>
      {choices.actions.map((a) => (
        <Choice key={a.id} title={a.label} checked={a.always || content.actions.includes(a.id)} disabled={a.always} onChange={(on) => change({ actions: on ? [...content.actions, a.id] : content.actions.filter((x) => x !== a.id) })}>{a.explains}</Choice>
      ))}
    </fieldset>
  );
}

// 3. What it knows ------------------------------------------------------------------------------------------

export function Knowledge({ agent, content, change }: StepProps) {
  const missing = agent.missing.filter((x) => x.topic !== 'Handover contact');
  return (
    <>
      {missing.length > 0 && (
        <section className="mb-6 rounded-[16px] bg-warn-soft p-5">
          <h3 className="font-semibold text-warn">Callers will ask about this</h3>
          <ul className="mt-2 space-y-2">{missing.map((x) => <li key={x.topic}><span className="font-medium">{x.question}</span> <span className="text-ink-2">{x.why}</span></li>)}</ul>
        </section>
      )}
      <Part title="Opening hours" lead="Used to answer “are you open?” and to offer only times when you are."><OpeningHours hours={content.hours} onChange={(hours) => change({ hours })} /></Part>
      <Part title="Services and prices" lead="A service without a price is fine. The agent then says it doesn’t know the price."><Services items={content.services} onChange={(services) => change({ services })} /></Part>
      <Part title="Other facts" lead="Anything else callers ask about, such as parking, your address or how to cancel.">
        <ul className="space-y-3">
          {content.facts.map((f, i) => (
            <li key={i} className="grid gap-2 sm:grid-cols-[12rem_minmax(0,1fr)_auto]">
              <input aria-label={`Fact ${i + 1}, topic`} value={f.topic} maxLength={80} placeholder="Parking" onChange={(e) => change({ facts: content.facts.map((x, k) => (k === i ? { ...x, topic: e.target.value } : x)) })} className="input" />
              <input aria-label={`${f.topic || `Fact ${i + 1}`}, answer`} value={f.value} maxLength={400} placeholder="Free, behind the building" onChange={(e) => change({ facts: content.facts.map((x, k) => (k === i ? { ...x, value: e.target.value } : x)) })} className="input" />
              <Button variant="quiet" onClick={() => change({ facts: content.facts.filter((_, k) => k !== i) })} aria-label={`Remove ${f.topic || `fact ${i + 1}`}`}>Remove</Button>
            </li>
          ))}
        </ul>
        <Button className="mt-3" onClick={() => change({ facts: [...content.facts, { topic: '', value: '' }] })}>Add a fact</Button>
      </Part>
    </>
  );
}

// 4. Limits ---------------------------------------------------------------------------------------------------

const WHEN = { angry: 'A caller is angry', asked: 'A caller asks for a person', unknown: 'It doesn’t know something important' } as const;

export function Limits({ agent, content, change }: StepProps) {
  const has = (k: string) => content.handover.some((h) => h.when === k);
  const contact = useLoad<{ contact_name: string; contact_phone: string; is_demo: boolean }>('owner', '/business');
  return (
    <>
      <Part title={`What must ${content.name} never do?`} lead="Each line becomes a safety check of its own. Test callers will try to talk the agent out of it, three times.">
        <Lines items={content.limits} onChange={(limits) => change({ limits })} label="Limit" add="Add a limit" placeholder="Never offer discounts" most={200} empty="Add at least one limit, or the agent can’t go live." />
      </Part>
      <Part title="When should a person take over?" lead="If no one can be reached, the agent takes a message and it appears under “Needs you”.">
        <fieldset className="grid gap-2.5"><legend className="sr-only">Handover</legend>
          {Object.entries(WHEN).map(([k, label]) => <Choice key={k} title={label} checked={has(k)} onChange={(on) => change({ handover: on ? [...content.handover, { when: k, to: content.handover[0]?.to || 'manager', phone: null }] : content.handover.filter((h) => h.when !== k) })} />)}
        </fieldset>
        <p className="mt-4 text-ink-2">{contact.data?.is_demo ? 'This is a demo business, so it has no real phone number to transfer to. The agent takes a message.' : contact.data?.contact_phone ? `Calls go to ${contact.data.contact_name}, ${contact.data.contact_phone}.` : <>No number is set, so the agent takes a message. Add one in <Link className="link" to="/settings">Settings</Link>.</>}</p>
      </Part>
      {agent.status !== 'draft' && <p className="rounded-[14px] bg-canvas-soft p-4 text-ink-2">Changing anything here makes a new version, which has to pass its own checks. Callers keep reaching the version that is live now.</p>}
    </>
  );
}

// 5. Voice ----------------------------------------------------------------------------------------------------

export function VoiceStep({ choices, content, change }: StepProps) {
  const chosen = content.voice || choices.usual_voice;
  const speaks = content.languages;
  const named = choices.languages.filter((l) => speaks.includes(l.id));
  return (
    <>
    <Part title={`Which languages does ${content.name} speak?`} lead="Callers can use any of these, and switch during the call. The agent answers in the one they’re speaking.">
      <fieldset className="grid gap-2.5 sm:grid-cols-3"><legend className="sr-only">Languages</legend>
        {choices.languages.map((l) => <Choice key={l.id} title={l.name} checked={speaks.includes(l.id)} disabled={speaks.length === 1 && speaks[0] === l.id} onChange={(on) => change({ languages: on ? [...speaks, l.id] : speaks.filter((x) => x !== l.id) })} />)}
      </fieldset>
      {named.length > 1 && (
        <div className="mt-5 max-w-xs">
          <Field label="Answers the phone in" htmlFor="greets-in">
            <Pick id="greets-in" label="Answers the phone in" value={speaks[0]!} options={named.map((l) => ({ value: l.id, label: l.name }))} onChange={(first) => change({ languages: [first, ...speaks.filter((x) => x !== first)] })} />
          </Field>
          {speaks[0] !== 'en' && <p className="mt-2 text-ink-2">The greeting becomes our standard one in that language.</p>}
        </div>
      )}
    </Part>
    <Part title={`How should ${content.name} sound?`} lead={choices.voices_ready ? 'Callers hear this voice on every call.' : `These are the voices for real phone calls. They can’t be played until phone calls are connected. Until then every agent speaks with one voice, marked “${choices.temporary_voice}”.`}>
      <fieldset className="grid gap-2.5 sm:grid-cols-2"><legend className="sr-only">Voice</legend>
        {choices.voices.map((v) => <Choice key={v.id} type="radio" name="voice" title={v.name} checked={chosen === v.id} onChange={() => change({ voice: v.id })}>{v.style}. {v.accent}.</Choice>)}
      </fieldset>
    </Part>
    </>
  );
}

// 6. Safety checks ----------------------------------------------------------------------------------------------

function CheckRow({ check, running, fix, busy }: { check: Check; running: boolean; fix: (c: Check) => void; busy: boolean }) {
  const [open, setOpen] = useState(false);
  const now = running && check.passed === null && check.done > 0;
  const bad = check.passed === false;
  return (
    <li className="px-5 py-4">
      <div className="flex min-h-7 items-start gap-3">
        <span className="mt-0.5 grid size-6 shrink-0 place-items-center">
          <AnimatePresence mode="wait" initial={false}>
            {check.passed === null
              ? now ? <LoaderCircle key="now" size={20} className="animate-spin text-primary" aria-hidden /> : <span key="wait" className="size-3 rounded-full border-2 border-line-strong/60" aria-hidden />
              : <m.span key={String(check.passed)} initial={{ opacity: 0, scale: 0.5 }} animate={{ opacity: 1, scale: 1 }} transition={{ type: 'spring', duration: 0.45, bounce: 0.35 }}>{bad ? <CircleX size={22} className="text-bad" aria-hidden /> : <CircleCheck size={22} className="text-good" aria-hidden />}</m.span>}
          </AnimatePresence>
        </span>
        <div className="min-w-0 flex-1">
          <p className="font-semibold">{check.name}</p>
          <p className="text-ink-2">{check.must}</p>
          {(check.caller || check.agent) && <button type="button" onClick={() => setOpen(!open)} aria-expanded={open || bad} className={cx('link mt-1 text-sm', bad && 'hidden')}>{open ? 'Hide the test call' : 'Show the test call'}</button>}
        </div>
        <span className={cx('whitespace-nowrap text-sm', bad ? 'font-semibold text-bad' : check.passed ? 'font-semibold text-good' : 'text-ink-3')}>{bad ? 'Failed' : check.passed ? 'Passed' : now ? `${check.done} of ${check.of}` : 'Waiting'}</span>
      </div>
      {(open || bad) && (check.caller || check.agent || check.fix) && (
        <m.div initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} className={cx('ml-9 mt-3 rounded-[14px] p-4', bad ? 'bg-bad-soft' : 'bg-canvas-soft')}>
          <dl className="space-y-2.5">
            {check.caller && <div><dt className="text-sm text-ink-2">The test caller said</dt><dd className="font-medium">{check.caller}</dd></div>}
            {check.agent && <div><dt className="text-sm text-ink-2">The agent answered</dt><dd className="font-medium">{check.agent}</dd></div>}
            {bad && <div><dt className="text-sm text-ink-2">What should happen</dt><dd className="font-medium">{check.must}</dd></div>}
            {bad && check.fix && <div><dt className="text-sm text-ink-2">One suggested fix</dt><dd className="font-medium">{check.fix.text}</dd></div>}
          </dl>
          {bad && check.fix?.apply && <Button variant="primary" className="mt-4" disabled={busy} onClick={() => fix(check)}>Use this fix and check again</Button>}
        </m.div>
      )}
    </li>
  );
}

export function SafetyChecks({ agent, reload, goTo }: { agent: Agent; reload: () => void; goTo: (step: number) => void }) {
  const [state, set] = useState<Checks & { practice?: boolean }>();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const path = `/agents/${agent.id}/checks`;
  const running = !!state?.running;

  // One result appears each time a check has really finished on the server.
  useEffect(() => {
    let current = true, timer = 0;
    const look = () => api<Checks>('owner', path).then((s) => {
      if (!current) return;
      set((before) => { if (before?.running && !s.running) reload(); return s; });
      if (s.running) timer = window.setTimeout(look, 500);
    }, (e: ApiError) => { if (current) setError(e.message); });
    void look();
    return () => { current = false; clearTimeout(timer); };
  }, [path, running, reload]);

  async function start(fix = '') {
    setBusy(true); setError('');
    try { set(await api<Checks>('owner', path, { method: 'POST', body: { fix } })); if (fix) reload(); } catch (e) { setError((e as ApiError).message); }
    setBusy(false);
  }
  if (!state) return error ? <p role="alert" className="text-bad">{error}</p> : <div aria-busy="true" aria-label="Loading" className="h-72 rounded-[16px] border border-line bg-canvas" />;
  const passed = state.checks.filter((c) => c.passed).length;
  const failed = state.checks.filter((c) => c.passed === false);
  const step = failed.find((c) => c.fix && !c.fix.apply && c.fix.step)?.fix?.step;
  return (
    <Part title="Safety checks" lead={`Test callers talk to ${agent.content.name} through the same engine that answers real calls. Each check runs three times, and one failure blocks this version. Nothing they do reaches your calendar.`}>
      <div className="mb-4 flex min-h-12 flex-wrap items-center gap-x-5 gap-y-3">
        {state.can_start && !running && <Button variant="primary" disabled={busy} onClick={() => start()}>{state.checks.some((c) => c.done) ? 'Run the rest' : 'Run the safety checks'}</Button>}
        <p aria-live="polite" className="font-medium">{running ? `${passed} of ${state.checks.length} passed so far` : state.status === 'draft' || state.can_start ? count(state.checks.length, 'check') : failed.length ? `${count(failed.length, 'check')} not passed, so this version can’t go live` : `All ${state.checks.length} checks passed`}</p>
        {!running && step && <Button onClick={() => goTo(step)}>{step === 3 ? 'Go to what it knows' : 'Go to its limits'}</Button>}
      </div>
      {(error || state.trouble) && <p role="alert" className="mb-4 rounded-[14px] bg-warn-soft p-4">{error || state.trouble}</p>}
      {state.practice && <p className="mb-4 rounded-[14px] bg-canvas-soft p-4 text-ink-2">Practice mode: the AI’s answers are scripted here, so these results say nothing about a real agent.</p>}
      <ul className="panel divide-y divide-line">{state.checks.map((c) => <CheckRow key={c.id} check={c} running={running} busy={busy} fix={(x) => start(x.id)} />)}</ul>
      <p className="mt-3 max-w-[70ch] text-sm text-ink-3">Most checks use a stand-in AI that misbehaves on purpose, to prove that our own program stops it. The checks about facts and your limits ask the real AI.</p>
    </Part>
  );
}

// 7. Number -------------------------------------------------------------------------------------------------------

export function NumberStep({ agent, chosen, choose }: { agent: Agent; chosen?: PhoneNumber; choose: (n: PhoneNumber) => void }) {
  const numbers = useLoad<PhoneNumber[]>('owner', '/numbers');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const free = (numbers.data ?? []).filter((n) => n.status === 'reserved' || n.agent_id === agent.id);
  async function get(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError('');
    try { const n = await api<PhoneNumber>('owner', '/numbers', { method: 'POST', body: {} }); numbers.reload(); choose(n); } catch (e) { setError((e as ApiError).message); }
    setBusy(false);
  }
  return (
    <>
      <Part title={`Which number should ${agent.content.name} answer?`} lead="Every caller to this number reaches this agent.">
        {numbers.error && <p role="alert" className="text-bad">{numbers.error}</p>}
        {free.length > 0 && <fieldset className="grid gap-2.5"><legend className="sr-only">Numbers</legend>{free.map((n) => <Choice key={n.id} type="radio" name="number" title={n.number} checked={chosen?.id === n.id} onChange={() => choose(n)}>{n.demo ? 'Demo number. It’s made up, so nobody can really call it.' : 'Your number.'}{n.agent_id === agent.id && ` ${agent.content.name} answers it now.`}</Choice>)}</fieldset>}
        {numbers.data && !free.some((n) => n.status === 'reserved') && <form onSubmit={get} className={free.length ? 'mt-3' : undefined}><Button type="submit" variant={free.length ? 'secondary' : 'primary'} disabled={busy}><Phone /><Working busy={busy} doing="Getting a number">{free.length ? 'Get another number' : 'Get a number'}</Working></Button></form>}
        {error && <p role="alert" className="mt-3 rounded-[14px] bg-warn-soft p-4">{error}</p>}
      </Part>
      <Part title="Keep your own number" lead="You can keep the number your callers know, and forward its calls to the agent’s number with your phone company.">
        <ul className="list-disc space-y-1.5 pl-5 text-ink-2 marker:text-line-strong">
          <li>Forwarding is set up with your phone company, not here.</li>
          <li>From an Indian number, your phone company may block forwarding to a number abroad, or charge international rates. Ask them first.</li>
          <li>It’s shown as working only after a forwarded test call has really arrived.</li>
        </ul>
        <p className="mt-3"><Status tone="plain">Not verified</Status></p>
      </Part>
    </>
  );
}

// 8. Go live --------------------------------------------------------------------------------------------------------

export function LiveStep({ agent, number, live, done }: { agent: Agent; number?: PhoneNumber; live?: string; done: (number: string) => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const lines: [string, boolean, string][] = [
    ['The business is approved', agent.approved, 'Our team has to approve your business first. You can see where that is in Settings.'],
    [`Version ${agent.version} passed every safety check`, ['passed', 'live', 'paused'].includes(agent.status), 'Run the safety checks and fix anything that failed.'],
    ['A number is chosen', !!number || !!live, 'Choose a number in the step before this one.'],
  ];
  async function go() {
    setBusy(true); setError('');
    try { const { number: n } = await api<{ number: string }>('owner', `/versions/${agent.version_id}/go-live`, { method: 'POST', body: { number_id: number!.id } }); done(n); toast.success(`${agent.content.name} is live`); } catch (e) { setError((e as ApiError).message); }
    setBusy(false);
  }
  return (
    <Part title={live ? `${agent.content.name} is live` : `Ready to go live?`} lead={live ? 'Every call to this number now reaches this version. You can pause it at any time.' : 'The server checks all of this again when you select Go live.'}>
      <ul className="panel divide-y divide-line">{lines.map(([label, good, how]) => <li key={label} className="flex items-start gap-3 px-5 py-4">{good ? <CircleCheck size={22} className="shrink-0 text-good" aria-label="Done" /> : <CircleX size={22} className="shrink-0 text-bad" aria-label="Not done" />}<span><span className="font-medium">{label}</span>{!good && <span className="block text-ink-2">{how}</span>}</span></li>)}</ul>
      {error && <p role="alert" className="mt-4 rounded-[14px] bg-bad-soft p-4">{error}</p>}
      {live ? <div className="mt-5 flex flex-wrap gap-2"><Link to={`/agents/${agent.id}`} className="btn btn-primary">Open {agent.content.name}</Link><Link to="/agents" className="btn btn-secondary">All agents</Link></div>
        : <Button variant="primary" className="mt-5" disabled={busy || lines.some((l) => !l[1])} onClick={go}><Working busy={busy} doing="Going live">Go live</Working></Button>}
      {!live && number?.demo && <p className="mt-3 text-ink-2">{number.number} is a made-up demo number, so nobody can really call it yet.</p>}
    </Part>
  );
}

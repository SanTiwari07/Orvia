import { CirclePause, Ellipsis, PhoneCall, Trash2 } from 'lucide-react';
import * as m from 'motion/react-m';
import { lazy, Suspense, useState, type ReactNode } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import { toast } from 'sonner';
import { api, useLoad, type ApiError } from '@/api';
import { brand } from '@/brand';
import type { Preview } from '@/call/CallScreen';
import { Symbol } from '@/ui/Logo';
import { LoadError } from '@/ui/Shell';
import { btn, Button, Menu, Status, cx } from '@/ui/kit';
import { standard } from '@/ui/motion';
import { useAsk } from '@/ui/useAsk';
import { day } from '@/ui/when';
import { hoursLine, statusOf, type Agent, type Choices, type Content } from './agent';
import { SafetyChecks } from './hire/steps';
import { OwnerShell } from './OwnerShell';

const CallScreen = lazy(() => import('@/call/CallScreen').then((x) => ({ default: x.CallScreen })));
const TABS = { overview: 'Overview', job: 'Job', checks: 'Safety checks', versions: 'Versions' } as const;
type Tab = keyof typeof TABS;

const Row = ({ label, children, to }: { label: string; children: ReactNode; to?: string }) => (
  <div className="grid gap-x-6 gap-y-1 px-5 py-4 sm:grid-cols-[10rem_minmax(0,1fr)_auto] sm:px-6">
    <dt className="text-ink-3">{label}</dt><dd className="min-w-0 font-medium">{children}</dd>{to && <dd><Link to={to} className="link text-sm" aria-label={`Change ${label.toLowerCase()}`}>Change</Link></dd>}
  </div>
);
const Listed = ({ items, none }: { items: string[]; none: string }) => (items.length ? <ul className="space-y-1">{items.map((x) => <li key={x}>{x}</li>)}</ul> : <span className="font-normal text-ink-3">{none}</span>);
const WHEN: Record<string, string> = { angry: 'a caller is angry', asked: 'a caller asks for a person', unknown: 'it doesn’t know something important' };

/** What happens next for this agent, said in one line with one button. */
function next(a: Agent): { text: string; label: string; step: number } | null {
  if (a.status === 'live') return null;
  if (a.status === 'paused') return { text: 'Paused. Callers can’t reach it, and its number is kept for you.', label: 'Go live again', step: 7 };
  if (a.status === 'passed') return { text: `Version ${a.version} passed its checks${a.live_version ? `. Callers still reach version ${a.live_version}.` : ' and is ready for a number.'}`, label: 'Go live', step: 7 };
  if (a.status === 'failed') return { text: `Version ${a.version} hasn’t passed its checks${a.live_version ? `. Callers still reach version ${a.live_version}.` : ', so it can’t go live.'}`, label: 'See the checks', step: 6 };
  return { text: a.step < 6 ? 'You haven’t finished hiring this agent.' : `Version ${a.version} still has to be checked${a.live_version ? `. Callers still reach version ${a.live_version}.` : '.'}`, label: a.step < 6 ? 'Continue' : 'Run the checks', step: Math.min(Math.max(a.step, 2), 6) };
}

export default function AgentPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const agent = useLoad<Agent>('owner', `/agents/${id}`);
  const choices = useLoad<Choices>('owner', '/hiring');
  const preview = useLoad<Preview>('owner', '/preview');
  const [tab, setTab] = useState<Tab>('overview');
  const [calling, setCalling] = useState(false);
  const { ask, dialog } = useAsk();
  const a = agent.data;
  const error = agent.error ?? choices.error;
  if (error || !a || !choices.data) return <OwnerShell><title>{`Agent, ${brand.name}`}</title>{error ? <LoadError message={error} retry={() => { agent.reload(); choices.reload(); }} /> : <div aria-busy="true" aria-label="Loading" className="h-96 rounded-[16px] border border-line bg-canvas" />}</OwnerShell>;

  const c: Content = a.content;
  const [tone, label] = statusOf(a.live_version ? 'live' : a.status);
  const todo = next(a);
  const voice = choices.data.voices.find((v) => v.id === (c.voice || choices.data!.usual_voice));
  const act = (path: string, said: string, away = false) => async () => { await api('owner', `/agents/${id}/${path}`, { method: 'POST' }); toast.success(said); if (away) navigate('/agents'); else agent.reload(); };
  const pause = () => ask({ title: `Pause ${c.name}?`, text: `Callers can’t reach ${c.name} until you start it again. Its number stays yours.`, button: 'Pause', run: act('pause', `${c.name} is paused`) });
  const remove = () => ask({ title: `Remove ${c.name}?`, text: `${c.name} stops for good and its number is given back. Past calls and their results stay.`, button: 'Remove agent', danger: true, run: act('remove', `${c.name} was removed`, true) });

  return (
    <OwnerShell>
      <title>{`${c.name}, ${brand.name}`}</title>
      <header className="mb-6 flex flex-wrap items-center gap-x-5 gap-y-4">
        <span className="grid size-16 shrink-0 place-items-center rounded-full bg-primary-soft"><Symbol size={38} /></span>
        <div className="min-w-0 flex-1 basis-52">
          <h1 className="flex flex-wrap items-center gap-x-3 gap-y-1 text-2xl font-bold tracking-[-0.025em]">{c.name}<Status tone={tone} className="tracking-normal">{label}</Status></h1>
          <p className="text-ink-2 first-letter:uppercase">{c.role}{a.number && <>, answers <span className="whitespace-nowrap font-medium text-ink">{a.number.number}</span></>}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {preview.data?.open && <Button variant="primary" onClick={() => setCalling(true)}><PhoneCall />Talk to {c.name}</Button>}
          {a.live_version && <Button onClick={pause}><CirclePause />Pause</Button>}
          <Menu trigger={<button type="button" aria-label="More" className={btn('quiet', 'btn-icon')}><Ellipsis /></button>} items={[{ label: 'Remove agent', icon: <Trash2 />, danger: true, onSelect: remove }]} />
        </div>
      </header>

      {todo && <section aria-label="Next step" className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-[16px] bg-primary-soft p-5 sm:px-6"><p className="min-w-0 flex-1 basis-60 font-medium">{todo.text}</p><Link to={`/agents/${a.id}/setup/${todo.step}`} className="btn btn-primary">{todo.label}</Link></section>}

      <div role="tablist" aria-label={c.name} className="mb-6 flex gap-x-6 overflow-x-auto border-b border-line">
        {(Object.keys(TABS) as Tab[]).map((t) => (
          <button key={t} type="button" role="tab" id={`tab-${t}`} aria-selected={tab === t} aria-controls="tab-panel" tabIndex={tab === t ? 0 : -1} onClick={() => setTab(t)}
            onKeyDown={(e) => { const all = Object.keys(TABS) as Tab[]; const by = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0; if (by) { const to = all[(all.indexOf(t) + by + all.length) % all.length]!; setTab(to); document.getElementById(`tab-${to}`)?.focus(); } }}
            className={cx('relative min-h-11 whitespace-nowrap font-medium transition-colors', tab === t ? 'text-ink' : 'text-ink-2 hover:text-ink')}>
            {TABS[t]}{tab === t && <m.span aria-hidden layoutId="tab-line" layoutDependency={tab} transition={standard} className="absolute inset-x-0 bottom-0 h-0.5 rounded-full bg-primary" />}
          </button>
        ))}
      </div>

      <div role="tabpanel" id="tab-panel" aria-labelledby={`tab-${tab}`}>
        {tab === 'overview' && (
          <dl className="panel divide-y divide-line">
            <Row label="Greeting" to={`/agents/${a.id}/setup/2`}>“{a.spoken_greeting}”</Row>
            <Row label="Open" to={`/agents/${a.id}/setup/3`}>{hoursLine(c.hours) || <span className="font-normal text-ink-3">Not set, so it can’t offer times</span>}</Row>
            <Row label="Voice" to={`/agents/${a.id}/setup/5`}>{voice?.name}, {voice?.style.toLowerCase()}, {voice?.accent}{!choices.data.voices_ready && <span className="block font-normal text-ink-2">Used for phone calls once they’re connected. Preview calls use one temporary voice.</span>}</Row>
            <Row label="Speaks" to={`/agents/${a.id}/setup/5`}>{c.languages.map((id) => choices.data!.languages.find((l) => l.id === id)?.name).join(', ')}</Row>
            <Row label="Number" to={`/agents/${a.id}/setup/7`}>{a.number ? <>{a.number.number}{a.number.demo && <span className="block font-normal text-ink-2">A made-up demo number. Nobody can really call it.</span>}</> : <span className="font-normal text-ink-3">None yet</span>}</Row>
            <Row label="Hands over when" to={`/agents/${a.id}/setup/4`}><Listed items={c.handover.map((h) => `${WHEN[h.when] ?? h.when}`.replace(/^./, (x) => x.toUpperCase()))} none="Only when a caller asks for a person" /></Row>
          </dl>
        )}
        {tab === 'job' && (
          <dl className="panel divide-y divide-line">
            <Row label="Duties" to={`/agents/${a.id}/setup/2`}><Listed items={c.duties} none="Not described yet" /></Row>
            <Row label="May do" to={`/agents/${a.id}/setup/2`}><Listed items={choices.data.actions.filter((x) => x.always || c.actions.includes(x.id)).map((x) => x.label)} none="" /></Row>
            <Row label="Knows" to={`/agents/${a.id}/setup/3`}><Listed items={a.facts.map((f) => `${f.topic}: ${f.value}`)} none="No facts yet" /></Row>
            <Row label="Never does" to={`/agents/${a.id}/setup/4`}><Listed items={c.limits} none="No limits yet" /></Row>
          </dl>
        )}
        {tab === 'checks' && <SafetyChecks agent={a} reload={agent.reload} goTo={(n) => navigate(`/agents/${a.id}/setup/${n}`)} />}
        {tab === 'versions' && (
          <>
            <p className="mb-4 max-w-[62ch] text-ink-2">Every saved change after a check makes a new version. Callers only ever reach a version that passed its own checks.</p>
            <ul className="panel divide-y divide-line">
              {a.versions.map((v) => {
                const [t, l] = statusOf(v.status);
                return (
                  <li key={v.number} className="flex min-h-16 flex-wrap items-center gap-x-5 gap-y-2 px-5 py-3 sm:px-6">
                    <span className="min-w-0 flex-1 basis-40"><span className="font-semibold">Version {v.number}</span><span className="block text-ink-2">{day(v.created_at)}</span></span>
                    <Status tone={t}>{l}</Status>
                    {v.number !== a.version && <Button onClick={() => ask({ title: `Bring back version ${v.number}?`, text: `Its job, facts, limits and voice become version ${a.status === 'draft' ? a.version : a.version + 1}, which has to pass its checks before callers reach it.`, button: 'Bring it back', run: async () => { await api('owner', `/agents/${id}/restore`, { method: 'POST', body: { version: v.number } }).catch((e: ApiError) => { throw e; }); toast.success(`Version ${v.number} is back as the newest one`); agent.reload(); } })}>Bring back</Button>}
                  </li>
                );
              })}
            </ul>
          </>
        )}
      </div>
      {dialog}
      {calling && <Suspense fallback={null}><CallScreen agent={{ name: c.name, role: c.role, number: a.number?.number ?? null }} line={{ path: '/preview', body: { agent: a.id } }} preview={preview.data!} close={() => setCalling(false)} /></Suspense>}
    </OwnerShell>
  );
}

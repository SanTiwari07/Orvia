import { ArrowLeft } from 'lucide-react';
import { useState, type ReactNode } from 'react';
import { Link, useParams, useSearchParams } from 'react-router';
import { api, useLoad } from '@/api';
import { brand } from '@/brand';
import { LoadError } from '@/ui/Shell';
import { Button, Empty, PageHeader, Segmented, Status } from '@/ui/kit';
import { Arrive } from '@/ui/motion';
import { useAsk } from '@/ui/useAsk';
import { lasted, moment } from '@/ui/when';
import { dollars } from './money';

export interface Call { id: string; business: string; agent: string; version: number; channel: string; audience: string; caller: string; started_at: string; seconds: number | null; outcome: string | null; blocked: number; cost: number; replies: number; typical_ms: number | null; slowest_ms: number | null; trouble: string }
interface OneCall extends Omit<Call, 'cost'> { words_typical_ms: number | null; words_slowest_ms: number | null; interruptions: number; ai: string; kept: boolean; events: { what: string; decision: string; at: string }[]; cost: { phone: number; speech: number; ai: number; total: number } }

export const CHANNEL: Record<string, string> = { phone: 'Phone', browser: 'Browser, through Twilio', preview: 'Preview', test: 'Safety check' };
const OUTCOME: Record<string, string> = { done: 'Booked', message: 'Took a message', transferred: 'Put through', answered: 'Answered', left: 'Hung up at once', error: 'Cut off by a fault' };
const DECISION: Record<string, string> = { saved: 'Done', blocked: 'Blocked', 'needs detail': 'Asked for more', 'not verified': 'Caller not verified', 'looked up': 'Looked up', unavailable: 'Not available', failed: 'Failed' };
const TARGET = 1500; // milliseconds from the caller's last word to the agent's first sound
const waiting = <div aria-busy="true" aria-label="Loading" className="h-96 border-y border-line" />;
export const seconds = (ms: number | null) => (ms === null ? 'Not measured' : `${(ms / 1000).toFixed(1)} s`);

const Outcome = ({ call }: { call: Pick<Call, 'outcome' | 'trouble'> }) => (!call.outcome ? <Status tone="good">Talking now</Status> : call.outcome === 'error' ? <Status tone="bad">{OUTCOME.error}</Status> : call.trouble ? <Status tone="warn">{OUTCOME[call.outcome] ?? call.outcome}, with a fault</Status> : <span>{OUTCOME[call.outcome] ?? call.outcome}</span>);

/** Calls in lines, used here and on the System page. */
export function CallLines({ calls }: { calls: Call[] }) {
  return (
    <ul className="divide-y divide-line border-y border-line">
      {calls.map((c) => (
        <li key={c.id} className="relative grid grid-cols-[minmax(0,1fr)_auto] gap-x-6 gap-y-1 py-4 transition-colors hover:bg-canvas md:grid-cols-[minmax(0,1.4fr)_minmax(0,1.3fr)_minmax(0,0.9fr)_auto]">
          <div className="min-w-0"><Link to={`/admin/calls/${c.id}`} className="font-semibold after:absolute after:inset-0">{c.business}</Link><p className="text-ink-2">{c.agent}, version {c.version}</p></div>
          <div className="min-w-0 max-md:order-3 max-md:col-span-2"><Outcome call={c} />{c.trouble && <p className="mt-0.5 break-words text-ink-2">{c.trouble}</p>}{c.blocked > 0 && <p className="mt-0.5 text-ink-2">{c.blocked} blocked</p>}</div>
          <div className="text-ink-2 max-md:order-4 max-md:col-span-2"><p>{CHANNEL[c.channel] ?? c.channel}</p><p className="tabular-nums">{moment(c.started_at)}{c.seconds !== null && `, ${lasted(c.seconds)}`}</p></div>
          <div className="text-right tabular-nums"><p>{dollars(c.cost)}</p>{c.typical_ms !== null && <p className={c.typical_ms > TARGET ? 'text-warn' : 'text-ink-2'}>{seconds(c.typical_ms)}<span className="sr-only"> typical wait</span></p>}</div>
        </li>
      ))}
    </ul>
  );
}

export default function Calls() {
  const { data, error, reload } = useLoad<Call[]>('admin', '/calls');
  const [params, setParams] = useSearchParams();
  const show = params.get('show') === 'faults' ? 'faults' : 'all';
  const faults = data?.filter((c) => c.trouble || c.outcome === 'error') ?? [];
  const calls = show === 'faults' ? faults : data;
  return (
    <>
      <title>{`Calls, ${brand.name}`}</title>
      <PageHeader title="Calls" lead="How each call went, how long callers waited for an answer, and what it cost. The latest 200, without anything callers said.">
        {!!data?.length && <Segmented value={show} label="Which calls to show" onChange={(v) => setParams(v === 'faults' ? { show: 'faults' } : {}, { replace: true })} options={[{ value: 'all', label: 'All calls' }, { value: 'faults', label: faults.length ? `With a fault (${faults.length})` : 'With a fault' }]} />}
      </PageHeader>
      {error ? <LoadError message={error} retry={reload} /> : !calls ? waiting : calls.length ? <Arrive key={show}><CallLines calls={calls} /></Arrive>
        : <Empty title={show === 'faults' ? 'No faults' : 'No calls yet'}>{show === 'faults' ? 'Calls that break, or that reported a problem, appear here.' : 'Every call to every business appears here.'}</Empty>}
    </>
  );
}

const Part = ({ title, children }: { title: string; children: ReactNode }) => <section className="grid gap-x-10 gap-y-3 border-t border-line py-7 lg:grid-cols-[12rem_minmax(0,1fr)]"><h2 className="font-semibold">{title}</h2><div className="min-w-0">{children}</div></section>;
const Figures = ({ rows }: { rows: [string, ReactNode][] }) => <dl className="max-w-md divide-y divide-line">{rows.map(([name, value]) => <div key={name} className="flex justify-between gap-6 py-2.5 first:pt-0"><dt className="text-ink-2">{name}</dt><dd className="text-right font-medium tabular-nums">{value}</dd></div>)}</dl>;

/** Reading what was said needs a reason, and the reason stays in the history. */
function Conversation({ call }: { call: OneCall }) {
  const { ask, dialog } = useAsk();
  const [lines, setLines] = useState<{ who: 'agent' | 'caller'; text: string }[]>();
  if (!call.kept) return <p className="text-ink-2">The words of this call aren’t kept.</p>;
  if (lines) return <Arrive><ol className="space-y-4">{lines.map((l, i) => <li key={i} className="grid gap-x-6 sm:grid-cols-[6rem_minmax(0,1fr)]"><span className="font-semibold">{l.who === 'agent' ? call.agent : 'Caller'}</span><span className="max-w-[66ch] break-words">{l.text}</span></li>)}</ol></Arrive>;
  return (
    <>
      <p className="mb-3 max-w-[62ch] text-ink-2">This is private to the business and its caller. Open it only to fix a problem or check a report.</p>
      <Button onClick={() => ask({ title: 'Read this conversation?', text: 'Your reason is written in the history with your name.', button: 'Read it', label: 'Reason', run: async (reason) => setLines(await api('admin', '/transcript-access', { method: 'POST', body: { call_id: call.id, reason } })) })}>Read conversation</Button>
      {dialog}
    </>
  );
}

export function CallPage() {
  const { id } = useParams();
  const { data: c, error, reload } = useLoad<OneCall>('admin', `/calls/${id}`);
  return (
    <>
      <title>{`Call, ${brand.name}`}</title>
      <Link to="/admin/calls" className="btn btn-quiet -ml-4 mb-3"><ArrowLeft />Calls</Link>
      {error ? <LoadError message={error} retry={reload} /> : !c ? waiting : (
        <>
          <header className="mb-8">
            <h1 className="text-2xl font-bold tracking-[-0.025em]">{c.business}</h1>
            <p className="mt-1 text-ink-2">{c.agent}, version {c.version}. {CHANNEL[c.channel] ?? c.channel}, {moment(c.started_at)}{c.seconds !== null && `, ${lasted(c.seconds)}`}.{c.caller && ` Caller’s number ${c.caller}.`}</p>
            <div className="mt-3"><Outcome call={c} /></div>
            {c.trouble && <p className="mt-2 max-w-[62ch] break-words">{c.trouble}</p>}
          </header>
          <Part title="Speed">
            <Figures rows={[['Replies', c.replies], ['First sound, typical', seconds(c.typical_ms)], ['First sound, slowest', seconds(c.slowest_ms)], ['AI’s first words, typical', seconds(c.words_typical_ms)], ['AI’s first words, slowest', seconds(c.words_slowest_ms)], ['Times the caller cut in', c.interruptions]]} />
            {c.channel === 'phone' || c.channel === 'browser' ? <p className="mt-3 max-w-[62ch] text-sm text-ink-2">Twilio makes the sound for this call, so its own delay isn’t in these times.</p> : <p className="mt-3 text-sm text-ink-2">The target for the first sound is {seconds(TARGET)}.</p>}
          </Part>
          <Part title="What it tried">
            {c.events.length ? <ul className="max-w-xl divide-y divide-line">{c.events.map((e, i) => <li key={i} className="flex flex-wrap justify-between gap-x-6 gap-y-1 py-2.5 first:pt-0"><span>{e.what}</span><Status tone={e.decision === 'saved' ? 'good' : e.decision === 'blocked' ? 'bad' : 'plain'}>{DECISION[e.decision] ?? e.decision}</Status></li>)}</ul> : <p className="text-ink-2">Nothing. It only talked.</p>}
          </Part>
          <Part title="Cost">
            <Figures rows={[['Phone', dollars(c.cost.phone)], ['Speech', dollars(c.cost.speech)], [c.ai ? `AI, ${c.ai}` : 'AI', dollars(c.cost.ai)], ['Together', dollars(c.cost.total)]]} />
          </Part>
          <Part title="Conversation"><Conversation call={c} /></Part>
        </>
      )}
    </>
  );
}

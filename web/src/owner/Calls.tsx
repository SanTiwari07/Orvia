import { ArrowLeft, Check } from 'lucide-react';
import { useState, type ReactNode } from 'react';
import { Link, useParams, useSearchParams } from 'react-router';
import { api, useLoad, type ApiError } from '@/api';
import { brand } from '@/brand';
import { LoadError } from '@/ui/Shell';
import { Button, Empty, PageHeader, Segmented, Status } from '@/ui/kit';
import { Arrive } from '@/ui/motion';
import { lasted, moment } from '@/ui/when';
import { Needs, type Need } from './Needs';
import { OwnerShell } from './OwnerShell';

interface Call { id: string; agent: string; caller: string; preview: boolean; started_at: string; seconds: number | null; outcome: string | null; result: string | null; follow_up: 'open' | 'done' | null }
interface OneCall extends Call { done: string[]; left: Need[]; kept: boolean }
interface Line { who: 'agent' | 'caller'; text: string }

const Preview = () => <span className="whitespace-nowrap rounded-full bg-canvas-soft px-2 py-0.5 text-xs font-medium text-ink-2">Preview call</span>;
const FollowUp = ({ state }: { state: Call['follow_up'] }) => (state === 'open' ? <Status tone="warn">Needs you</Status> : state === 'done' ? <Status tone="good">Done</Status> : <span className="text-ink-3">None</span>);
const waiting = <div aria-busy="true" aria-label="Loading" className="h-96 rounded-[16px] border border-line bg-canvas" />;

function List({ calls }: { calls: Call[] }) {
  return (
    <div className="panel overflow-hidden">
      <table className="w-full text-left max-md:block">
        <thead className="border-b border-line text-sm text-ink-3 max-md:sr-only">
          <tr><th scope="col" className="py-3 pl-6 pr-4 font-medium">Caller</th><th scope="col" className="px-4 py-3 font-medium">Result</th><th scope="col" className="px-4 py-3 font-medium">Agent</th><th scope="col" className="px-4 py-3 font-medium">When</th><th scope="col" className="py-3 pl-4 pr-6 font-medium">Follow-up</th></tr>
        </thead>
        <tbody className="divide-y divide-line max-md:block">
          {calls.map((c) => (
            <tr key={c.id} className="relative align-top transition-colors hover:bg-canvas max-md:grid max-md:grid-cols-[minmax(0,1fr)_auto] max-md:gap-x-4 max-md:gap-y-1 max-md:p-5">
              <td className="md:py-4 md:pl-6 md:pr-4"><Link to={`/calls/${c.id}`} className="font-semibold after:absolute after:inset-0">{c.caller}</Link>{c.preview && <span className="mt-1 block"><Preview /></span>}</td>
              <td className="max-md:order-3 max-md:col-span-2 md:max-w-[26rem] md:px-4 md:py-4">{c.outcome ? c.result : <span className="font-medium text-good">Talking now</span>}</td>
              <td className="text-ink-2 max-md:order-4 md:px-4 md:py-4">{c.agent}</td>
              <td className="whitespace-nowrap tabular-nums text-ink-2 max-md:order-5 md:px-4 md:py-4"><time dateTime={c.started_at}>{moment(c.started_at)}</time></td>
              <td className="max-md:justify-self-end md:py-4 md:pl-4 md:pr-6"><FollowUp state={c.follow_up} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function Calls() {
  const [params, setParams] = useSearchParams();
  const show = params.get('show') === 'needs' ? 'needs' : 'all';
  const calls = useLoad<Call[]>('owner', '/calls');
  const needs = useLoad<Need[]>('owner', '/follow-ups');
  const error = calls.error ?? needs.error;
  const reload = () => { calls.reload(); needs.reload(); };
  const open = needs.data?.filter((n) => n.status === 'open').length ?? 0;
  return (
    <OwnerShell>
      <title>{`Calls, ${brand.name}`}</title>
      <PageHeader title="Calls" lead="What each caller wanted, and what your agent did about it.">
        {!!calls.data?.length && <Segmented value={show} label="Which calls to show" onChange={(v) => setParams(v === 'needs' ? { show: 'needs' } : {}, { replace: true })} options={[{ value: 'all', label: 'All calls' }, { value: 'needs', label: open ? `Needs you (${open})` : 'Needs you' }]} />}
      </PageHeader>
      {error ? <LoadError message={error} retry={reload} /> : !calls.data || !needs.data ? waiting
        : !calls.data.length ? <Arrive rise={8}><Empty title="No calls yet" action={<Link to="/agents" className="btn btn-primary">Go to your agents</Link>}>Each call your agents answer appears here, with its result in one line.</Empty></Arrive>
        : show === 'all' ? <List calls={calls.data} />
        : needs.data.length ? <Needs items={needs.data} changed={reload} /> : <Empty title="Nobody is waiting for you">When a caller needs a person, or leaves a message, they appear here.</Empty>}
    </OwnerShell>
  );
}

/** What was said. It is only fetched when the owner asks for it. */
function Conversation({ call, agent }: { call: string; agent: string }) {
  const [lines, setLines] = useState<Line[]>();
  const [error, setError] = useState('');
  const see = () => { setError(''); api<Line[]>('owner', `/calls/${call}/conversation`).then(setLines, (e: ApiError) => setError(e.message)); };
  if (!lines) return <><p className="mb-3 max-w-[62ch] text-ink-2">The words are kept for a short time, in case you need to check what was promised.</p><Button onClick={see}>See conversation</Button>{error && <p role="alert" className="mt-3 text-bad">{error}</p>}</>;
  return (
    <Arrive><ol className="space-y-4">
      {lines.map((l, i) => <li key={i} className="grid gap-x-6 sm:grid-cols-[6rem_minmax(0,1fr)]"><span className={l.who === 'agent' ? 'font-semibold text-primary-active' : 'font-semibold'}>{l.who === 'agent' ? agent : 'Caller'}</span><span className="max-w-[66ch] break-words">{l.text}</span></li>)}
      {!lines.length && <li className="text-ink-2">Nothing was said.</li>}
    </ol></Arrive>
  );
}

const Part = ({ title, children }: { title: string; children: ReactNode }) => <section className="grid gap-x-10 gap-y-3 border-t border-line py-7 lg:grid-cols-[12rem_minmax(0,1fr)]"><h2 className="font-semibold">{title}</h2><div className="min-w-0">{children}</div></section>;

export function CallPage() {
  const { id } = useParams();
  const { data: c, error, reload } = useLoad<OneCall>('owner', `/calls/${id}`);
  return (
    <OwnerShell>
      <title>{`Call, ${brand.name}`}</title>
      <Link to="/calls" className="btn btn-quiet -ml-4 mb-3"><ArrowLeft />Calls</Link>
      {error ? <LoadError message={error} retry={reload} /> : !c ? waiting : (
        <>
          <header className="mb-8">
            <h1 className="max-w-[34ch] text-2xl font-bold tracking-[-0.025em]">{c.outcome ? c.result : `${c.agent} is talking to them now`}</h1>
            <p className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-ink-2"><span className="tabular-nums">{c.caller}</span><span>{c.agent} answered on {moment(c.started_at)}{c.seconds !== null && <>, {lasted(c.seconds)}</>}</span>{c.preview && <Preview />}</p>
          </header>
          <Part title="Done">
            {c.done.length ? <ul className="space-y-2">{c.done.map((d) => <li key={d} className="flex gap-2.5"><Check size={18} className="mt-0.5 shrink-0 text-good" aria-hidden />{d}</li>)}</ul> : <p className="text-ink-2">Nothing was saved in this call.</p>}
          </Part>
          <Part title="Left for you">
            {c.left.length ? <Needs items={c.left} changed={reload} onCallPage /> : <p className="text-ink-2">Nothing.</p>}
          </Part>
          <Part title="Conversation">{c.kept ? <Conversation call={c.id} agent={c.agent} /> : <p className="text-ink-2">{c.outcome ? 'The words of this call are no longer kept.' : 'It can be read after the call.'}</p>}</Part>
        </>
      )}
    </OwnerShell>
  );
}

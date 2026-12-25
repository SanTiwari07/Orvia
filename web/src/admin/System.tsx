import { RefreshCw } from 'lucide-react';
import * as m from 'motion/react-m';
import { useState } from 'react';
import { useLoad } from '@/api';
import { brand } from '@/brand';
import { LoadError } from '@/ui/Shell';
import { Button, PageHeader, Status, type Tone } from '@/ui/kit';
import { CallLines, type Call } from './Calls';
import { dollars } from './money';
import { TestCall } from './TestCall';

interface Part { id: string; name: string; state: 'connected' | 'not connected' | 'error'; detail: string; fix: string }
interface Usage { free: { ai_requests: number; ai_requests_limit: number; listening_minutes: number; listening_limit: number; voice_characters: number; voice_limit: number; credit: number; credit_limit: number } | null; today: { ai: number; ai_limit: number; demo_minutes: number; demo_limit: number; judge_minutes: number; judge_limit: number } }

interface Now { live: Call[]; failed: Call[]; faults: Call[] }

const STATE: Record<Part['state'], { tone: Tone; label: string }> = {
  connected: { tone: 'good', label: 'Connected' },
  'not connected': { tone: 'plain', label: 'Not connected' },
  error: { tone: 'bad', label: 'Error' },
};

function Limit({ name, used, most, show }: { name: string; used: number; most: number; show: (n: number) => string }) {
  const share = most ? Math.min(1, used / most) : 1;
  return (
    <div className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-6 gap-y-2 py-4">
      <dt className="font-medium">{name}</dt>
      <dd className="tabular-nums text-ink-2">{show(used)} of {show(most)}</dd>
      <div aria-hidden className="col-span-2 h-1.5 overflow-hidden rounded-full bg-canvas-soft"><m.div initial={{ scaleX: 0 }} animate={{ scaleX: share }} transition={{ duration: 0.52, ease: [0.16, 1, 0.3, 1] }} className={share >= 1 ? 'h-full origin-left bg-bad' : 'h-full origin-left bg-primary'} /></div>
    </div>
  );
}

const minutes = (n: number) => `${n} min`;
const count = (n: number) => n.toLocaleString('en-IN');

const Some = ({ title, none, calls }: { title: string; none: string; calls: Call[] }) => <div><h2 className="mb-3 text-lg font-semibold tracking-[-0.01em]">{title}</h2>{calls.length ? <CallLines calls={calls} /> : <p className="text-ink-2">{none}</p>}</div>;

export default function System() {
  const parts = useLoad<Part[]>('admin', '/health');
  const usage = useLoad<Usage>('admin', '/usage');
  const now = useLoad<Now>('admin', '/now');
  const [turns, setTurns] = useState(0);
  const today = usage.data?.today;
  const free = usage.data?.free;
  return (
    <>
      <title>{`System, ${brand.name}`}</title>
      <PageHeader title="System" lead="Every part the service needs, and what to do when one isn’t working.">
        <Button onClick={() => { setTurns(turns + 1); parts.reload(); usage.reload(); now.reload(); }}><m.span animate={{ rotate: turns * 360 }} transition={{ duration: 0.52 }} className="grid"><RefreshCw /></m.span>Check again</Button>
      </PageHeader>
      <div className="grid gap-x-16 gap-y-12 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
        <section aria-label="Parts" aria-busy={!parts.data && !parts.error}>
          {parts.error ? <LoadError message={parts.error} retry={parts.reload} /> : (
            <ul className="min-h-[21rem] divide-y divide-line border-y border-line">
              {parts.data?.map((p) => (
                <li key={p.id} className="grid gap-x-6 gap-y-1 py-4 sm:grid-cols-[8rem_minmax(0,1fr)_auto]">
                  <h2 className="font-semibold">{p.name}</h2>
                  <div className="max-sm:order-3">
                    <p>{p.detail}</p>
                    {p.fix && <p className="mt-0.5 text-ink-2">{p.fix}</p>}
                  </div>
                  <div className="max-sm:mb-1"><Status tone={STATE[p.state].tone}>{STATE[p.state].label}</Status></div>
                </li>
              ))}
            </ul>
          )}
          <TestCall />
          {now.data && (
            <div className="mt-10 space-y-9">
              <Some title="Calls going on" none="Nobody is on a call right now." calls={now.data.live} />
              <Some title="Failed in the last ten minutes" none="None." calls={now.data.failed} />
              {now.data.faults.length > 0 && <Some title="Latest faults" none="" calls={now.data.faults.slice(0, 5)} />}
            </div>
          )}
          {now.error && <p role="alert" className="mt-8 text-bad">{now.error}</p>}
        </section>
        <section aria-busy={!today && !usage.error}>
          <h2 className="text-lg font-semibold tracking-[-0.01em]">Today’s limits</h2>
          <p className="mt-1 text-ink-2">New calls stop politely at each limit. They start again at midnight, India time{free && ', except the AI, which follows Google’s clock'}.</p>
          {usage.error ? <p role="alert" className="mt-4 text-bad">{usage.error}</p> : (
            <dl className="mt-3 min-h-[24.5rem] divide-y divide-line">
              {today && <>
                {free ? <>
                  <Limit name="Free AI requests" used={free.ai_requests} most={free.ai_requests_limit} show={count} />
                  <Limit name="Listening" used={free.listening_minutes} most={free.listening_limit} show={minutes} />
                  <Limit name="Characters spoken" used={free.voice_characters} most={free.voice_limit} show={count} />
                  <Limit name="Free Deepgram credit, in total" used={free.credit} most={free.credit_limit} show={dollars} />
                </> : <Limit name="AI spending" used={today.ai} most={today.ai_limit} show={dollars} />}
                <Limit name="Public demo calls" used={today.demo_minutes} most={today.demo_limit} show={minutes} />
                <Limit name="Judges’ calls" used={today.judge_minutes} most={today.judge_limit} show={minutes} />
              </>}
            </dl>
          )}
        </section>
      </div>
    </>
  );
}

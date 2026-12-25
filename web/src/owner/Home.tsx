import { CircleCheck, Plus } from 'lucide-react';
import type { ReactNode } from 'react';
import { Link } from 'react-router';
import { useLoad } from '@/api';
import { brand } from '@/brand';
import { Symbol } from '@/ui/Logo';
import { LoadError } from '@/ui/Shell';
import { Empty, PageHeader, Status } from '@/ui/kit';
import { count } from '@/ui/when';
import { statusOf } from './agent';
import { Needs, type Need } from './Needs';
import { OwnerShell } from './OwnerShell';

interface HomeAgent { id: number; name: string; role: string; number: string | null; status: string; step: number; calls_today: number }
interface Today { calls: number; previews: number; bookings: number; messages: number; transferred: number }
interface HomeData { part: 'morning' | 'afternoon' | 'evening'; status: string; needs: Need[]; waiting: number; today: Today; agents: HomeAgent[] }

const hire = <Link to="/agents/new" className="btn btn-primary"><Plus />Hire an agent</Link>;

function Section({ title, more, children }: { title: ReactNode; more?: ReactNode; children: ReactNode }) {
  return (
    <section>
      <div className="mb-3 flex items-baseline justify-between gap-4"><h2 className="text-lg font-semibold tracking-[-0.01em]">{title}</h2>{more}</div>
      {children}
    </section>
  );
}

/** Four counts from real records, in one quiet list. */
function TodayList({ today }: { today: Today }) {
  const rows: [string, number][] = [['Calls answered', today.calls], ['Bookings', today.bookings], ['Messages', today.messages], ['Passed to a person', today.transferred]];
  return (
    <>
      <dl className="panel divide-y divide-line px-5 sm:px-6">
        {rows.map(([label, n]) => <div key={label} className="flex items-baseline justify-between gap-6 py-3"><dt className="text-ink-2">{label}</dt><dd className="text-xl font-semibold tabular-nums">{n}</dd></div>)}
      </dl>
      {today.previews > 0 && <p className="mt-2 text-sm text-ink-3">{today.previews === today.calls ? (today.calls === 1 ? 'It was a preview call, not a customer.' : 'They were all preview calls, not customers.') : `${count(today.previews, 'of them was a preview call, not a customer.', 'of them were preview calls, not customers.')}`}</p>}
    </>
  );
}

function AgentRow({ a }: { a: HomeAgent }) {
  const [tone, label] = statusOf(a.number ? 'live' : a.status);
  return (
    <li className="flex flex-wrap items-center gap-x-5 gap-y-3 p-5 sm:px-6">
      <span className="grid size-11 shrink-0 place-items-center rounded-full bg-primary-soft"><Symbol size={27} /></span>
      <div className="min-w-0 flex-1 basis-36">
        <h3 className="font-semibold"><Link to={`/agents/${a.id}`} className="hover:underline hover:underline-offset-4">{a.name}</Link></h3>
        <p className="text-ink-2 first-letter:uppercase">{a.role}{a.number && <>, <span className="whitespace-nowrap">{a.number}</span></>}</p>
        <p className="tabular-nums text-ink-2 sm:hidden">{count(a.calls_today, 'call')} today</p>
      </div>
      <p className="tabular-nums text-ink-2 max-sm:hidden">{count(a.calls_today, 'call')} today</p>
      <Status tone={tone}>{label}</Status>
      {!a.number && a.status !== 'paused' && <Link to={`/agents/${a.id}/setup/${Math.min(7, Math.max(2, a.step))}`} className="btn btn-secondary max-sm:w-full">Continue setup</Link>}
    </li>
  );
}

export default function Home() {
  const { data, error, reload } = useLoad<HomeData>('owner', '/home');
  return (
    <OwnerShell>
      <title>{`Home, ${brand.name}`}</title>
      {error ? <LoadError message={error} retry={reload} /> : !data ? <div aria-busy="true" aria-label="Loading" className="h-96 rounded-[16px] border border-line bg-canvas" /> : (
        <>
          <PageHeader title={`Good ${data.part}`} lead={data.status === 'pending' ? <>We’re checking your business name. Your agents can go live after that. <Link to="/settings" className="link">See its status</Link></> : undefined} />
          {!data.agents.length ? <Empty title="Hire your first agent" action={hire}>Tell it the job the way you’d tell a new colleague. It can’t answer calls until it passes its safety checks.</Empty> : (
            <div className="grid gap-x-10 gap-y-10 lg:grid-cols-[minmax(0,1.9fr)_minmax(0,1fr)]">
              <Section title={data.waiting ? `Needs you (${data.waiting})` : 'Needs you'} more={data.waiting > data.needs.length && <Link to="/calls?show=needs" className="link">See all {data.waiting}</Link>}>
                {data.needs.length ? <Needs items={data.needs} changed={reload} /> : (
                  <p className="panel flex items-center gap-3 p-5 text-ink-2 sm:px-6"><CircleCheck size={20} className="shrink-0 text-good" aria-hidden />Nobody is waiting for you. When a caller needs a person, they appear here.</p>
                )}
              </Section>
              <Section title="Today"><TodayList today={data.today} /></Section>
              <div className="lg:col-span-2">
                <Section title="Your agents" more={<Link to="/agents/new" className="link">Hire another</Link>}>
                  <ul className="panel divide-y divide-line">{data.agents.map((a) => <AgentRow key={a.id} a={a} />)}</ul>
                </Section>
              </div>
            </div>
          )}
        </>
      )}
    </OwnerShell>
  );
}

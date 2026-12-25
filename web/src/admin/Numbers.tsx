import { useLoad } from '@/api';
import { brand } from '@/brand';
import { LoadError } from '@/ui/Shell';
import { Empty, PageHeader, Status, type Tone } from '@/ui/kit';
import { Arrive } from '@/ui/motion';
import { count, day } from '@/ui/when';

interface One { id: number; number: string; demo: boolean; status: 'free' | 'reserved' | 'live' | 'resting'; business: string; agent: string; rests_until: string | null; forwarded: boolean }
const STATE: Record<One['status'], [Tone, string]> = { free: ['plain', 'Free'], reserved: ['warn', 'Kept for a business'], live: ['good', 'Live'], resting: ['plain', 'Resting'] };

export default function Numbers() {
  const { data, error, reload } = useLoad<{ free: number; numbers: One[] }>('admin', '/numbers');
  return (
    <>
      <title>{`Numbers, ${brand.name}`}</title>
      <PageHeader title="Numbers" lead="Every phone number, and which agent answers it. A number that a business gives up rests before anyone else gets it." />
      {error ? <LoadError message={error} retry={reload} /> : !data ? <div aria-busy="true" aria-label="Loading" className="h-96 border-y border-line" /> : <Arrive>
        {data.free < 2 && (
          <p className="mb-6 max-w-[72ch] rounded-[16px] bg-warn-soft px-5 py-4 text-warn">
            <strong className="font-semibold">{data.free ? 'Only one real number is free.' : 'No real number is free.'}</strong> New agents can’t go live without one. Get a US number in the Twilio Console, then run <code className="whitespace-nowrap">python3 run.py twilio</code> to add it.
          </p>
        )}
        {data.numbers.length ? (
          <ul className="divide-y divide-line border-y border-line">
            {data.numbers.map((n) => (
              <li key={n.id} className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-6 gap-y-1 py-4 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)_auto]">
                <div><p className="whitespace-nowrap font-semibold tabular-nums">{n.number}</p>{n.demo && <p className="text-sm text-ink-2">Made up, for demos</p>}</div>
                <div className="min-w-0 max-sm:order-3 max-sm:col-span-2">{n.business ? <><p>{n.business}</p>{n.agent && <p className="text-ink-2">{n.agent} answers{n.forwarded && ', and forwarding works'}</p>}</> : <p className="text-ink-2">{n.rests_until ? `Free again on ${day(n.rests_until)}` : 'Nobody has it'}</p>}</div>
                <Status tone={STATE[n.status][0]}>{STATE[n.status][1]}</Status>
              </li>
            ))}
          </ul>
        ) : <Empty title="No numbers yet">Numbers appear here once Twilio is set up.</Empty>}
        {data.numbers.length > 0 && <p className="mt-4 text-ink-2">{count(data.numbers.length, 'number')} in all.</p>}
      </Arrive>}
    </>
  );
}

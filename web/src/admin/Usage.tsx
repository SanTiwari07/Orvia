import { useLoad } from '@/api';
import { brand } from '@/brand';
import { LoadError } from '@/ui/Shell';
import { Empty, PageHeader } from '@/ui/kit';
import { Arrive } from '@/ui/motion';
import { count } from '@/ui/when';
import { dollars } from './money';

interface Part { name: string; calls: number; minutes: number; phone: number; speech: number; ai: number; cost: number }
interface Data { month: { calls: number; cost: number }; today: { calls: number; cost: number }; businesses: (Part & { id: number; agents: Part[] })[] }

const right = 'py-3 pl-4 text-right tabular-nums';
const Money = ({ p }: { p: Part }) => <><td className={right}>{p.calls}</td><td className={`${right} max-sm:hidden`}>{p.minutes}</td><td className={`${right} max-md:hidden`}>{dollars(p.phone)}</td><td className={`${right} max-md:hidden`}>{dollars(p.speech)}</td><td className={`${right} max-md:hidden`}>{dollars(p.ai)}</td><td className={`${right} font-semibold`}>{dollars(p.cost)}</td></>;
const head = (words: string, extra = '') => <th scope="col" className={`py-2 pl-4 text-right font-medium ${extra}`}>{words}</th>;

export default function Usage() {
  const { data, error, reload } = useLoad<Data>('admin', '/usage');
  return (
    <>
      <title>{`Usage and cost, ${brand.name}`}</title>
      <PageHeader title="Usage and cost" lead="What this month’s calls cost us, at each provider’s list price. Free credit is counted as if it were paid. Businesses never see this." />
      {error ? <LoadError message={error} retry={reload} /> : !data ? <div aria-busy="true" aria-label="Loading" className="h-96 border-y border-line" /> : <Arrive>
        <p className="mb-8 text-lg"><strong className="font-semibold tabular-nums">{dollars(data.month.cost)}</strong> for {count(data.month.calls, 'call')} this month, and <span className="tabular-nums">{dollars(data.today.cost)}</span> for {count(data.today.calls, 'call')} today.</p>
        {data.businesses.length ? (
          <table className="w-full">
            <thead className="border-b border-line text-sm text-ink-3"><tr><th scope="col" className="py-2 text-left font-medium">Business and agent</th>{head('Calls')}{head('Minutes', 'max-sm:hidden')}{head('Phone', 'max-md:hidden')}{head('Speech', 'max-md:hidden')}{head('AI', 'max-md:hidden')}{head('Cost')}</tr></thead>
            {data.businesses.map((b) => (
              <tbody key={b.id} className="border-b border-line">
                <tr><th scope="rowgroup" className="py-3 text-left font-semibold">{b.name}</th><Money p={b} /></tr>
                {b.agents.map((a, i) => <tr key={i} className="text-ink-2"><th scope="row" className="py-3 pl-5 text-left font-normal">{a.name}</th><Money p={a} /></tr>)}
              </tbody>
            ))}
          </table>
        ) : <Empty title="No calls this month">The cost of each business and agent appears here after its first call.</Empty>}
      </Arrive>}
    </>
  );
}

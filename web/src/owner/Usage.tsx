import * as m from 'motion/react-m';
import { useLoad } from '@/api';
import { brand } from '@/brand';
import { LoadError } from '@/ui/Shell';
import { PageHeader } from '@/ui/kit';
import { count, day } from '@/ui/when';
import { OwnerShell } from './OwnerShell';

interface UsageData { calls: number; minutes: number; agents: { name: string; calls: number; minutes: number }[]; weeks: { starts: string; calls: number; minutes: number }[] }

const cell = 'py-3 text-right tabular-nums';

export default function Usage() {
  const { data, error, reload } = useLoad<UsageData>('owner', '/usage');
  const most = Math.max(1, ...(data?.weeks.map((w) => w.minutes) ?? []));
  return (
    <OwnerShell>
      <title>{`Usage, ${brand.name}`}</title>
      <PageHeader title="Usage" lead="Calls answered and minutes used. Preview calls are included." />
      {error ? <LoadError message={error} retry={reload} /> : !data ? <div aria-busy="true" aria-label="Loading" className="h-96 rounded-[16px] border border-line bg-canvas" /> : (
        <div className="grid items-start gap-x-14 gap-y-12 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
          <section>
            <h2 className="mb-2 text-lg font-semibold tracking-[-0.01em]">By week</h2>
            <table className="w-full">
              <thead className="border-b border-line text-sm text-ink-3"><tr><th scope="col" className="w-32 py-2 text-left font-medium">Week from</th><th scope="col" className="py-2 text-left font-medium">Minutes</th><th scope="col" className="w-20 py-2 text-right font-medium">Calls</th></tr></thead>
              <tbody className="divide-y divide-line">
                {[...data.weeks].reverse().map((w, i) => (
                  <tr key={w.starts}>
                    <th scope="row" className="whitespace-nowrap py-3 pr-4 text-left font-medium">{i === 0 ? 'This week' : day(`${w.starts}T12:00:00`)}</th>
                    <td className="py-3">
                      <div className="flex items-center gap-3">
                        <div aria-hidden className="h-4 min-w-0 flex-1"><m.div initial={{ scaleX: 0 }} animate={{ scaleX: w.minutes / most }} transition={{ duration: 0.52, delay: i * 0.03, ease: [0.16, 1, 0.3, 1] }} className="h-full origin-left rounded-r bg-primary" /></div>
                        <span className="w-10 text-right tabular-nums">{w.minutes}</span>
                      </div>
                    </td>
                    <td className={cell}>{w.calls}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
          <section>
            <h2 className="mb-2 text-lg font-semibold tracking-[-0.01em]">This month</h2>
            {data.agents.length ? (
              <table className="w-full">
                <thead className="border-b border-line text-sm text-ink-3"><tr><th scope="col" className="py-2 text-left font-medium">Agent</th><th scope="col" className="py-2 text-right font-medium">Calls</th><th scope="col" className="py-2 text-right font-medium">Minutes</th></tr></thead>
                <tbody className="divide-y divide-line">
                  {data.agents.map((a) => <tr key={a.name}><th scope="row" className="py-3 text-left font-medium">{a.name}</th><td className={cell}>{a.calls}</td><td className={cell}>{a.minutes}</td></tr>)}
                </tbody>
                {data.agents.length > 1 && <tfoot className="border-t border-line-strong font-semibold"><tr><th scope="row" className="py-3 text-left">Together</th><td className={cell}>{data.calls}</td><td className={cell}>{data.minutes}</td></tr></tfoot>}
              </table>
            ) : <p className="border-t border-line pt-3 text-ink-2">{count(0, 'call')} so far this month.</p>}
          </section>
        </div>
      )}
    </OwnerShell>
  );
}

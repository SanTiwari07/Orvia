import { useLoad } from '@/api';
import { brand } from '@/brand';
import { LoadError } from '@/ui/Shell';
import { Empty, PageHeader } from '@/ui/kit';
import { Arrive } from '@/ui/motion';
import { moment } from '@/ui/when';

interface Entry { at: string; who: string; business: string; what: string; detail: string }

export default function History() {
  const { data, error, reload } = useLoad<Entry[]>('admin', '/history');
  return (
    <>
      <title>{`History, ${brand.name}`}</title>
      <PageHeader title="History" lead="Who did what. Nobody can change these, and they never hold a caller’s details. The latest 300 are shown." />
      {error ? <LoadError message={error} retry={reload} /> : !data ? <div aria-busy="true" className="h-96 border-y border-line" /> : !data.length ? <Empty title="Nothing yet">Sign-ins, approvals and changes appear here.</Empty> : (
        <Arrive><ol className="divide-y divide-line border-y border-line">
          {data.map((h, i) => (
            <li key={data.length - i} className="grid gap-x-8 gap-y-0.5 py-3 md:grid-cols-[9.5rem_minmax(0,1.6fr)_minmax(0,1fr)]">
              <time dateTime={h.at} className="tabular-nums text-ink-2">{moment(h.at)}</time>
              <div className="min-w-0"><p className="font-medium">{h.what}</p>{h.detail && <p className="max-w-[62ch] text-ink-2">{h.detail}</p>}</div>
              <div className="min-w-0 text-ink-2">{h.business && <p>{h.business}</p>}{h.who && <p>{h.who}</p>}</div>
            </li>
          ))}
        </ol></Arrive>
      )}
    </>
  );
}

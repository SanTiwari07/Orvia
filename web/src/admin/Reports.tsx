import * as m from 'motion/react-m';
import { Link } from 'react-router';
import { toast } from 'sonner';
import { api, useLoad } from '@/api';
import { brand } from '@/brand';
import { useCountAgain } from './AdminLayout';
import { BUSINESS_STATUS, type BusinessStatus } from './Businesses';
import { LoadError } from '@/ui/Shell';
import { Button, Empty, PageHeader, Status } from '@/ui/kit';
import { Arrive } from '@/ui/motion';
import { useAsk } from '@/ui/useAsk';
import { moment } from '@/ui/when';

interface Report { id: number; at: string; about: string; kind: keyof typeof KIND; text: string; contact: string; open: boolean; reason: string; businesses: { id: number; name: string; status: BusinessStatus }[] }
const KIND = { 'private details': 'Asked for private details', pretending: 'Pretended to be someone else', 'threats or money': 'Threats or demands for money', other: 'Something else' };

export default function Reports() {
  const { data, error, reload } = useLoad<Report[]>('admin', '/reports');
  const countAgain = useCountAgain();
  const { ask, dialog } = useAsk();
  const close = (r: Report) => ask({
    title: `Close the report about ${r.about}?`, text: 'Write down what you checked, so the next person knows. Closed reports are deleted after 30 days.', label: 'What you found', hint: 'At least 10 characters.', button: 'Close report',
    run: async (reason) => { await api('admin', `/reports/${r.id}`, { method: 'POST', body: { reason } }); toast.success('Report closed'); reload(); countAgain(); },
  });
  return (
    <>
      <title>{`Reports, ${brand.name}`}</title>
      <PageHeader title="Reports" lead="What people told us on the public page. A report never stops a business by itself, because anyone can send one." />
      {error ? <LoadError message={error} retry={reload} /> : !data ? <div aria-busy="true" className="h-96 border-y border-line" /> : !data.length ? <Empty title="No reports">When someone reports an agent, it appears here for you to check.</Empty> : (
        <Arrive><ul className="divide-y divide-line border-y border-line">
          {data.map((r) => (
            <m.li key={r.id} layout="position" className="grid gap-x-8 gap-y-4 py-5 md:grid-cols-[minmax(0,1fr)_auto]">
              <div className="min-w-0">
                <h2 className="font-semibold">{r.about}</h2>
                <p className="text-ink-2">{KIND[r.kind]}, {moment(r.at)}</p>
                <p className="mt-3 max-w-[68ch] whitespace-pre-wrap">{r.text}</p>
                {r.contact && <p className="mt-3 text-ink-2">Contact: {r.contact}</p>}
                {r.businesses.length > 0 && (
                  <p className="mt-3 text-ink-2">This could be {r.businesses.map((b, i) => <span key={b.id}>{i > 0 && ', '}<Link to="/admin/businesses" className="link">{b.name}</Link> ({BUSINESS_STATUS[b.status].label.toLowerCase()})</span>)}.</p>
                )}
                {r.reason && <p className="mt-3 max-w-[68ch]"><span className="font-medium">What we found:</span> {r.reason}</p>}
              </div>
              <div className="flex items-start">{r.open ? <Button onClick={() => close(r)}>Close</Button> : <Status tone="plain">Closed</Status>}</div>
            </m.li>
          ))}
        </ul></Arrive>
      )}
      {dialog}
    </>
  );
}

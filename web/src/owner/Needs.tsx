import { Check, Phone } from 'lucide-react';
import { AnimatePresence } from 'motion/react';
import * as m from 'motion/react-m';
import { Link } from 'react-router';
import { toast } from 'sonner';
import { api, type ApiError } from '@/api';
import { Button, Status } from '@/ui/kit';
import { leave } from '@/ui/motion';
import { moment } from '@/ui/when';

export interface Need { id: number; call: string; agent: string; name: string | null; phone: string | null; wants: string; status: 'open' | 'done'; at: string }

const capital = (text: string) => text.replace(/^./, (x) => x.toUpperCase());

/** People who are waiting for the owner: who, what they want, and what to do about it. */
export function Needs({ items, changed, onCallPage = false }: { items: Need[]; changed: () => void; onCallPage?: boolean }) {
  const mark = (n: Need, state: 'done' | 'open') => api('owner', `/follow-ups/${n.id}/${state}`, { method: 'POST' });
  const failed = (e: ApiError) => { toast.error(e.message); };
  const reopen = (n: Need) => mark(n, 'open').then(changed, failed);
  const finish = (n: Need) => mark(n, 'done').then(() => { changed(); toast.success('Marked as done', { action: { label: 'Undo', onClick: () => void reopen(n) } }); }, failed);

  return (
    <ul className="panel divide-y divide-line">
      <AnimatePresence initial={false}>
        {items.map((n) => (
          <m.li key={n.id} exit={{ opacity: 0, transition: leave }} className="grid gap-x-6 gap-y-4 p-5 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center sm:px-6">
            <div className="min-w-0">
              <p className="flex flex-wrap items-baseline gap-x-2.5"><span className="font-semibold">{n.name ?? 'Unknown caller'}</span>{n.phone && <span className="whitespace-nowrap tabular-nums text-ink-2">{n.phone}</span>}</p>
              <p className="max-w-[62ch] break-words">{capital(n.wants)}</p>
              <p className="mt-1 text-sm text-ink-3">{n.agent} spoke to them on <span className="whitespace-nowrap">{moment(n.at)}.</span>{!onCallPage && <> <Link to={`/calls/${n.call}`} className="link whitespace-nowrap font-medium">See the call</Link></>}</p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {n.status === 'open' ? <>
                {n.phone && <a href={`tel:${n.phone.replace(/[^+\d]/g, '')}`} className="btn btn-primary"><Phone />Call back</a>}
                <Button onClick={() => void finish(n)}><Check />Mark as done</Button>
              </> : <><Status tone="good">Done</Status><Button variant="quiet" onClick={() => void reopen(n)}>Open again</Button></>}
            </div>
          </m.li>
        ))}
      </AnimatePresence>
    </ul>
  );
}

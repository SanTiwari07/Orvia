import { AnimatePresence } from 'motion/react';
import * as m from 'motion/react-m';
import { toast } from 'sonner';
import { api, useLoad } from '@/api';
import { brand } from '@/brand';
import { useCountAgain } from './AdminLayout';
import { LoadError } from '@/ui/Shell';
import { Button, PageHeader, Status, type Tone } from '@/ui/kit';
import { Arrive, leave } from '@/ui/motion';
import { useAsk } from '@/ui/useAsk';
import { count, day } from '@/ui/when';

export type BusinessStatus = 'pending' | 'approved' | 'suspended';
export const BUSINESS_STATUS: Record<BusinessStatus, { tone: Tone; label: string }> = {
  pending: { tone: 'warn', label: 'Waiting for approval' },
  approved: { tone: 'good', label: 'Approved' },
  suspended: { tone: 'bad', label: 'Suspended' },
};
interface Business { id: number; name: string; wanted_name: string; owner: string; status: BusinessStatus; reason: string; warning: string; is_demo: boolean; agents: number; live_numbers: number; created_at: string }
const renamed = (b: Business) => b.status === 'approved' && !!b.wanted_name;
interface Review { id: number; business: string; agent: string; problems: { said: string; why: string }[]; at: string }

export default function Businesses() {
  const list = useLoad<Business[]>('admin', '/businesses');
  const reviews = useLoad<Review[]>('admin', '/reviews');
  const countAgain = useCountAgain();
  const { ask, dialog } = useAsk();
  const send = (path: string, done: string) => async (reason: string, more: object = {}) => {
    await api('admin', path, { method: 'POST', body: { reason, ...more } });
    toast.success(done);
    list.reload(); reviews.reload(); countAgain();
  };

  const approve = (b: Business) => ask({
    title: `Approve ${b.name}?`,
    text: b.status === 'suspended' ? 'The owner can sign in again. Nothing restarts by itself, so they put each agent live again.' : 'First check that it’s a real business, and that the person who signs in works there. After this, agents that pass their checks can go live.',
    button: `Approve ${b.name}`, run: (reason) => send(`/businesses/${b.id}/approve`, `${b.name} is approved`)(reason, { name: b.name }),
  });
  const newName = (b: Business, allow: boolean) => ask(allow ? {
    title: `Approve the name ${b.wanted_name}?`,
    text: `First check that ${b.name} may use this name. Its agents say it from the next call.`,
    button: 'Approve this name', run: (reason) => send(`/businesses/${b.id}/name`, `The name is now ${b.wanted_name}`)(reason, { allow, name: b.wanted_name }),
  } : {
    title: `Refuse the name ${b.wanted_name}?`, text: `Agents keep answering as ${b.name}. The owner sees your reason.`,
    label: 'Reason', button: 'Refuse this name', run: (reason) => send(`/businesses/${b.id}/name`, `The name stays ${b.name}`)(reason, { allow, name: b.wanted_name }),
  });
  const suspend = (b: Business) => ask({
    title: `Suspend ${b.name}?`, danger: true,
    text: 'This works at once. The owner is signed out, new calls are refused, calls in progress end and its numbers stop.',
    label: 'Reason', hint: 'At least 10 characters. Only admins see it.', button: `Suspend ${b.name}`, run: send(`/businesses/${b.id}/suspend`, `${b.name} is suspended`),
  });
  const decide = (r: Review, allow: boolean) => ask({
    title: allow ? `Allow these words for ${r.agent}?` : `Refuse these words for ${r.agent}?`, danger: !allow,
    text: allow ? 'Only this exact text is allowed. If the owner changes it, it comes back here.' : 'The agent can’t go live until the owner changes them.',
    label: 'Reason', hint: `At least 10 characters. The owner of ${r.business} sees it.`, button: allow ? 'Allow these words' : 'Refuse these words', run: (reason) => send(`/reviews/${r.id}`, allow ? 'Allowed' : 'Refused')(reason, { allow }),
  });
  const error = list.error ?? reviews.error;

  return (
    <>
      <title>{`Businesses, ${brand.name}`}</title>
      <PageHeader title="Businesses" lead="Nothing goes live until a person here has approved the business." />
      {error ? <LoadError message={error} retry={() => { list.reload(); reviews.reload(); }} /> : !list.data || !reviews.data ? <div aria-busy="true" className="h-96 border-y border-line" /> : (
        <Arrive className="relative grid gap-12">
          <AnimatePresence initial={false} mode="popLayout">
          {reviews.data.length > 0 && (
            <m.section exit={{ opacity: 0, transition: leave }} aria-labelledby="jobs">
              <h2 id="jobs" className="text-lg font-semibold tracking-[-0.01em]">Jobs to check</h2>
              <p className="mt-1 text-ink-2">Our rules weren’t sure about these words, so the agent can’t go live until you decide.</p>
              <ul className="relative mt-4 divide-y divide-line border-y border-line">
                <AnimatePresence initial={false} mode="popLayout">
                {reviews.data.map((r) => (
                  <m.li key={r.id} layout="position" exit={{ opacity: 0, transition: leave }} className="grid gap-x-8 gap-y-4 py-5 md:grid-cols-[minmax(0,1fr)_auto]">
                    <div>
                      <h3 className="font-semibold">{r.agent} <span className="font-normal text-ink-2">at {r.business}</span></h3>
                      {r.problems.map((p) => <div key={p.said + p.why} className="mt-3"><q className="font-medium">{p.said}</q><p className="mt-0.5 max-w-[62ch] text-ink-2">{p.why}</p></div>)}
                    </div>
                    <div className="flex items-start gap-2"><Button onClick={() => decide(r, true)}>Allow</Button><Button onClick={() => decide(r, false)}>Refuse</Button></div>
                  </m.li>
                ))}
                </AnimatePresence>
              </ul>
            </m.section>
          )}
          </AnimatePresence>
          <m.section layout="position" aria-labelledby="all">
            <h2 id="all" className={reviews.data.length ? 'mb-4 text-lg font-semibold tracking-[-0.01em]' : 'sr-only'}>All businesses</h2>
            <ul className="divide-y divide-line border-y border-line">
              {list.data.map((b) => (
                <m.li key={b.id} layout="position" className="grid gap-x-8 gap-y-3 py-5 md:grid-cols-[minmax(0,1fr)_11.5rem_12.5rem]">
                  <div className="min-w-0">
                    <h3 className="font-semibold">{b.name}</h3>
                    <p className="text-ink-2">{b.is_demo ? 'Demo business' : b.owner || 'No owner yet'}</p>
                    <p className="text-ink-2">{count(b.agents, 'agent')}, {count(b.live_numbers, 'live number')}. Added {day(b.created_at)}.</p>
                    {b.wanted_name && <p className="mt-2 max-w-[62ch]">Wants the name <span className="font-semibold">{b.wanted_name}</span>. {renamed(b) && `Its agents answer as ${b.name} until you decide.`}</p>}
                    {b.warning && <p className="mt-2 max-w-[62ch] text-warn">{b.warning}</p>}
                    {b.reason && b.status === 'suspended' && <p className="mt-2 max-w-[62ch]"><span className="font-medium">Reason:</span> {b.reason}</p>}
                    {b.wanted_name && <div className="mt-3 flex flex-wrap gap-2"><Button variant={renamed(b) ? 'primary' : 'secondary'} onClick={() => newName(b, true)}>Approve name</Button><Button onClick={() => newName(b, false)}>Refuse name</Button></div>}
                  </div>
                  <div className="max-md:order-first md:pt-1.5"><Status tone={renamed(b) ? 'warn' : BUSINESS_STATUS[b.status].tone}>{renamed(b) ? 'New name to check' : BUSINESS_STATUS[b.status].label}</Status></div>
                  <div className="flex items-start gap-2 md:justify-end">
                    {b.status !== 'approved' && <Button variant={b.status === 'pending' ? 'primary' : 'secondary'} onClick={() => approve(b)}>Approve</Button>}
                    {b.status !== 'suspended' && <Button variant="quiet" onClick={() => suspend(b)} className="max-md:first:-ml-4 md:-mr-4">Suspend</Button>}
                  </div>
                </m.li>
              ))}
            </ul>
          </m.section>
        </Arrive>
      )}
      {dialog}
    </>
  );
}

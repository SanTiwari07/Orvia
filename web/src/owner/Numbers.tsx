import { Phone } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { toast } from 'sonner';
import { api, useLoad, type ApiError } from '@/api';
import { brand } from '@/brand';
import { LoadError } from '@/ui/Shell';
import { btn, Button, Empty, Menu, PageHeader, Status, Working } from '@/ui/kit';
import { Arrive } from '@/ui/motion';
import { useAsk } from '@/ui/useAsk';
import { day } from '@/ui/when';
import type { PhoneNumber } from './agent';
import { OwnerShell } from './OwnerShell';

interface Owned extends PhoneNumber { forwarded_from: string | null; forwarded_at: string | null }
interface Someone { id: number; name: string; number: string | null; step: number }

export default function Numbers() {
  const navigate = useNavigate();
  const numbers = useLoad<Owned[]>('owner', '/numbers');
  const agents = useLoad<Someone[]>('owner', '/agents');
  const [busy, setBusy] = useState(false);
  const { ask, dialog } = useAsk();
  const error = numbers.error ?? agents.error;
  const ready = numbers.data && agents.data;
  const free = agents.data?.filter((a) => !a.number) ?? [];
  const kept = numbers.data?.some((n) => n.status === 'reserved');

  async function get() {
    if (busy) return;
    setBusy(true);
    try {
      const n = await api<Owned>('owner', '/numbers', { method: 'POST' });
      toast.success(`${n.number} is kept for you`);
      numbers.reload();
    } catch (e) { toast.error((e as ApiError).message); }
    setBusy(false);
  }
  const giveBack = (n: Owned) => ask({ title: `Give back ${n.number}?`, text: 'Someone else may get it later. If callers already know it, keep it.', button: 'Give it back', danger: true, run: async () => { await api('owner', `/numbers/${n.id}/release`, { method: 'POST' }); toast.success('The number was given back'); numbers.reload(); } });
  const button = <Button variant="primary" onClick={() => void get()} aria-disabled={busy}><Phone /><Working busy={busy} doing="Getting a number">Get a number</Working></Button>;

  return (
    <OwnerShell>
      <title>{`Phone numbers, ${brand.name}`}</title>
      <PageHeader title="Phone numbers" lead="Each number is answered by one agent.">{ready && numbers.data!.length > 0 && !kept && button}</PageHeader>
      {error ? <LoadError message={error} retry={() => { numbers.reload(); agents.reload(); }} /> : !ready ? <div aria-busy="true" aria-label="Loading" className="h-40 rounded-[16px] border border-line bg-canvas" />
        : !numbers.data!.length ? <Arrive rise={8}><Empty title="No numbers yet" action={button}>Keep a number for an agent now, or get one in the last step of hiring.</Empty></Arrive>
        : (
          <ul className="panel divide-y divide-line">
            {numbers.data!.map((n) => (
              <li key={n.id} className="grid gap-x-6 gap-y-3 p-5 sm:grid-cols-[minmax(0,1fr)_auto_auto] sm:items-center sm:px-6">
                <div className="min-w-0">
                  <h2 className="text-lg font-semibold tabular-nums tracking-[-0.01em]">{n.number}</h2>
                  <p className="text-ink-2">{n.agent ? <>Answered by <Link to={`/agents/${n.agent_id}`} className="link">{n.agent}</Link></> : 'Kept for you. No agent answers it yet.'}</p>
                  {n.demo ? <p className="mt-1 text-sm text-ink-3">A made-up demo number. Nobody can really call it.</p>
                    : n.forwarded_from ? <p className="mt-1 text-sm text-good">Calls forwarded from {n.forwarded_from} arrive here. The last one came on {day(n.forwarded_at!)}.</p> : null}
                </div>
                <Status tone={n.status === 'live' ? 'good' : 'plain'}>{n.status === 'live' ? 'Live' : 'Waiting'}</Status>
                {n.status === 'live' ? <Link to={`/agents/${n.agent_id}`} className="btn btn-secondary">Change</Link> : (
                  <div className="flex flex-wrap gap-2">
                    {free.length > 0 && <Menu trigger={<button type="button" className={btn('secondary')}>Give it to an agent</button>} items={free.map((a) => ({ label: a.name, onSelect: () => navigate(`/agents/${a.id}/setup/7`) }))} />}
                    <Button variant="quiet" onClick={() => giveBack(n)}>Give back</Button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      {ready && numbers.data!.some((n) => !n.demo) && (
        <section className="mt-10 max-w-[68ch]">
          <h2 className="text-lg font-semibold tracking-[-0.01em]">Keep the number your customers know</h2>
          <p className="mt-1 text-ink-2">Ask your phone company to forward calls from your own number to one of these. From an Indian number they may block this, or charge international rates, so ask first. It’s shown as working here only after a real forwarded call arrives.</p>
        </section>
      )}
      {dialog}
    </OwnerShell>
  );
}

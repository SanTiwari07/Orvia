import * as m from 'motion/react-m';
import { lazy, Suspense, useState } from 'react';
import { useLoad } from '@/api';
import { brand } from '@/brand';
import type { Callee, Preview } from '@/call/CallScreen';
import { Plus } from 'lucide-react';
import { Link } from 'react-router';
import { Symbol } from '@/ui/Logo';
import { LoadError } from '@/ui/Shell';
import { Button, Empty, PageHeader, Status } from '@/ui/kit';
import { Arrive } from '@/ui/motion';
import { count } from '@/ui/when';
import { statusOf } from './agent';
import { OwnerShell } from './OwnerShell';

const CallScreen = lazy(() => import('@/call/CallScreen').then((m) => ({ default: m.CallScreen })));

interface Agent extends Callee { id: number; status: string; step: number; calls_week: number }
const hire = <Link to="/agents/new" className="btn btn-primary"><Plus />Hire an agent</Link>;

export default function Agents() {
  const agents = useLoad<Agent[]>('owner', '/agents');
  const preview = useLoad<Preview>('owner', '/preview');
  const [calling, setCalling] = useState<Agent>();
  const error = agents.error ?? preview.error;
  const ready = agents.data && preview.data;
  return (
    <OwnerShell>
      <title>{`Agents, ${brand.name}`}</title>
      <PageHeader title="Agents" lead={ready && agents.data!.length > 0 && !preview.data!.open ? preview.data!.why : undefined}>{ready && agents.data!.length > 0 && hire}</PageHeader>
      {error ? <LoadError message={error} retry={() => { agents.reload(); preview.reload(); }} />
        : !ready ? <div aria-busy="true" aria-label="Loading" className="h-28 rounded-[16px] border border-line bg-canvas" />
        : agents.data!.length === 0 ? <Arrive rise={8}><Empty title="Hire your first agent" action={hire}>Tell it the job the way you’d tell a new colleague. It can’t answer calls until it passes its safety checks.</Empty></Arrive>
        : (
          <ul className="panel divide-y divide-line">
            {agents.data!.map((a, i) => {
              const [tone, label] = statusOf(a.number ? 'live' : a.status);
              return (
                <m.li key={a.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(i, 4) * 0.06 }} className="flex flex-wrap items-center gap-x-5 gap-y-4 p-5 sm:px-6">
                  <span className="grid size-14 shrink-0 place-items-center rounded-full bg-primary-soft"><Symbol size={34} /></span>
                  <div className="min-w-0 flex-1 basis-32">
                    <h2 className="text-lg font-semibold tracking-[-0.01em]"><Link to={`/agents/${a.id}`} className="hover:underline hover:underline-offset-4">{a.name}</Link></h2>
                    <p className="text-ink-2 first-letter:uppercase">{a.role}{a.number && `, ${a.number}`}</p>
                    <p className="tabular-nums text-ink-2 sm:hidden">{count(a.calls_week, 'call')} this week</p>
                  </div>
                  <p className="tabular-nums text-ink-2 max-sm:hidden">{count(a.calls_week, 'call')} this week</p>
                  <Status tone={tone}>{label}</Status>
                  {a.step < 8 && a.status !== 'live' && <Link to={`/agents/${a.id}/setup/${Math.min(7, Math.max(2, a.step))}`} className="btn btn-secondary max-sm:w-full">Continue hiring</Link>}
                  {preview.data!.open && <Button variant="primary" className="max-sm:w-full" onClick={() => setCalling(a)}>Talk to {a.name}</Button>}
                </m.li>
              );
            })}
          </ul>
        )}
      {calling && <Suspense fallback={null}><CallScreen agent={calling} line={{ path: '/preview', body: { agent: calling.id } }} preview={preview.data!} close={() => setCalling(undefined)} /></Suspense>}
    </OwnerShell>
  );
}

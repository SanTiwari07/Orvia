import * as m from 'motion/react-m';
import { lazy, Suspense, useState } from 'react';
import { useLoad } from '@/api';
import { brand } from '@/brand';
import type { Callee, Preview } from '@/call/CallScreen';
import { Symbol } from '@/ui/Logo';
import { LoadError } from '@/ui/Shell';
import { Button, Empty, PageHeader, Status, type Tone } from '@/ui/kit';
import { Arrive } from '@/ui/motion';
import { OwnerShell } from './OwnerShell';

const CallScreen = lazy(() => import('@/call/CallScreen').then((m) => ({ default: m.CallScreen })));

interface Agent extends Callee { id: number; status: string }
const STATUS: Record<string, [Tone, string]> = { live: ['good', 'Live'], paused: ['warn', 'Paused'], failed: ['bad', 'Checks failed'], passed: ['good', 'Checks passed'], checking: ['warn', 'Being checked'], retired: ['plain', 'Retired'] };

export default function Agents() {
  const agents = useLoad<Agent[]>('owner', '/agents');
  const preview = useLoad<Preview>('owner', '/preview');
  const [calling, setCalling] = useState<Agent>();
  const error = agents.error ?? preview.error;
  const ready = agents.data && preview.data;
  return (
    <OwnerShell>
      <title>{`Agents, ${brand.name}`}</title>
      <PageHeader title="Agents" lead={ready && agents.data!.length > 0 && !preview.data!.open ? preview.data!.why : undefined} />
      {error ? <LoadError message={error} retry={() => { agents.reload(); preview.reload(); }} />
        : !ready ? <div aria-busy="true" aria-label="Loading" className="h-28 rounded-[16px] border border-line bg-canvas" />
        : agents.data!.length === 0 ? <Arrive rise={8}><Empty title="No agents yet">Hiring an agent comes in a later version. Your agents will be listed here.</Empty></Arrive>
        : (
          <ul className="panel divide-y divide-line">
            {agents.data!.map((a, i) => {
              const [tone, label] = STATUS[a.status] ?? ['plain', 'Not live'];
              return (
                <m.li key={a.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(i, 4) * 0.06 }} className="flex flex-wrap items-center gap-x-5 gap-y-4 p-5 sm:px-6">
                  <span className="grid size-14 shrink-0 place-items-center rounded-full bg-primary-soft"><Symbol size={34} /></span>
                  <div className="min-w-0 flex-1 basis-32">
                    <h2 className="text-lg font-semibold tracking-[-0.01em]">{a.name}</h2>
                    <p className="text-ink-2 first-letter:uppercase">{a.role}{a.number && `, ${a.number}`}</p>
                  </div>
                  <Status tone={tone}>{label}</Status>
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

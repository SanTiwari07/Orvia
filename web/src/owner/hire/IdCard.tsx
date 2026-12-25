import { AnimatePresence } from 'motion/react';
import * as m from 'motion/react-m';
import type { ReactNode } from 'react';
import { Symbol } from '@/ui/Logo';
import { Waveform } from '@/ui/Waveform';
import { Status } from '@/ui/kit';
import { leave, useCalm } from '@/ui/motion';
import { hoursLine, statusOf, type Agent, type Choices } from '../agent';

/** A line that fades to its new words when what the owner entered changes it. Its height is kept. */
const Line = ({ label, children }: { label: string; children?: string }) => (
  <div className="grid min-h-13 grid-cols-[5.25rem_minmax(0,1fr)] items-baseline gap-3 py-3">
    <dt className="text-sm text-ink-3">{label}</dt>
    <dd className="min-w-0 font-medium">
      <AnimatePresence mode="wait" initial={false}>
        <m.span key={children ?? ''} initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, transition: leave }} className={children ? 'block' : 'block font-normal text-ink-3'}>{children || 'Not set yet'}</m.span>
      </AnimatePresence>
    </dd>
  </div>
);

const few = (items: string[], most = 3) => (items.length > most ? `${items.slice(0, most).join(', ')} and ${items.length - most} more` : items.join(', '));
const FACE = 'sheet col-start-1 row-start-1 overflow-hidden [backface-visibility:hidden]';

/**
 * The agent's ID card. It stays beside every step and fills in from what the owner really entered.
 * `live` turns it over, once, and only after the server has said the agent is live.
 */
export function IdCard({ agent, name, role, choices, read, sounding = false, live, children }: {
  agent?: Agent; name: string; role: string; choices?: Choices; read?: (bar: number, bars: number) => number; sounding?: boolean; live?: string; children?: ReactNode;
}) {
  const calm = useCalm();
  const c = agent?.content;
  const [tone, label] = statusOf(agent?.status ?? 'draft');
  const voice = choices?.voices.find((v) => v.id === (c?.voice || choices.usual_voice));
  return (
    <div className="[perspective:1500px]">
      <m.div initial={false} animate={{ rotateY: live ? 180 : 0 }} transition={{ duration: calm ? 0 : 0.9, ease: [0.2, 0.7, 0.2, 1] }} className="grid [transform-style:preserve-3d]">
        <section aria-label="Agent card" aria-hidden={!!live} className={FACE}>
          <div className="relative flex items-center gap-4 bg-[linear-gradient(115deg,#eae6ff,#e8f1ff)] px-6 pb-5 pt-6">
            <span className="grid size-16 shrink-0 place-items-center rounded-full bg-surface shadow-1"><Symbol size={38} /></span>
            <div className="min-w-0">
              <p className="truncate text-xl font-bold tracking-[-0.02em]">{name || 'Your new agent'}</p>
              <p className="truncate text-ink-2 first-letter:uppercase">{role || 'Role not chosen yet'}</p>
            </div>
          </div>
          <div className="px-6 pt-4"><Waveform active={sounding} read={read ?? ((i, n) => 0.1 + 0.16 * Math.sin((i / n) * Math.PI) ** 2)} bars={41} className="h-9" /></div>
          <dl className="divide-y divide-line px-6 pb-2">
            <Line label="Job">{c && few(c.duties, 1)}</Line>
            <Line label="Open">{c && hoursLine(c.hours)}</Line>
            <Line label="Knows">{c && few([...c.services.map((s) => s.name), ...c.facts.map((f) => f.topic)])}</Line>
            <Line label="Never">{c && few(c.limits, 1).replace(/^(never|do not|don['’]t|no) /i, '').replace(/^./, (x) => x.toUpperCase())}</Line>
            <Line label="Voice">{agent && agent.step >= 5 && voice ? `${voice.name}, ${voice.style.toLowerCase()}` : undefined}</Line>
          </dl>
          <div className="flex items-center justify-between gap-3 border-t border-line px-6 py-4"><span className="text-sm text-ink-3">{agent ? `Version ${agent.version}` : 'Not saved yet'}</span><Status tone={tone}>{label}</Status></div>
        </section>
        <section aria-label="Live number" aria-hidden={!live} className={`${FACE} flex flex-col items-center justify-center gap-3 p-8 text-center [transform:rotateY(180deg)]`} style={{ background: 'linear-gradient(160deg, #fff, #eae6ff 58%, #dcebff)' }}>
          <span className="grid size-20 place-items-center rounded-full bg-surface shadow-1"><Symbol size={48} /></span>
          <p className="mt-2 text-lg text-ink-2">{name} answers</p>
          <p className="text-2xl font-bold tabular-nums tracking-[-0.02em]">{live}</p>
          {live && <m.span initial={calm ? false : { opacity: 0, scale: 0.7 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.75, duration: 0.42 }}><Status tone="good" className="text-base">Live</Status></m.span>}
          {children}
        </section>
      </m.div>
    </div>
  );
}

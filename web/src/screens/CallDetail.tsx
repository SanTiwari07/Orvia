import { ArrowLeft, Ban, Check, Clock, Copy, Pause, Play, Repeat2, Undo2 } from 'lucide-react';
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { Link, useParams } from 'react-router';
import { toast } from 'sonner';
import { useStore } from '@/app/store';
import { isLive, OUTCOME_LABEL, total } from '@/domain/calls';
import { toolById } from '@/domain/registry';
import type { Call, CallEvent, TurnLatency } from '@/domain/types';
import { Button, clock, cx, Plug, plural, secs, Tip, useNow, when } from '@/ui/kit';
import { NotFound } from './NotFound';

const TOOL_OUT = {
  ok: { label: 'Done', icon: Check, cls: 'text-good' },
  denied: { label: 'Refused', icon: Ban, cls: 'text-bad' },
  timeout: { label: 'No reply', icon: Clock, cls: 'text-warn' },
  cancelled: { label: 'Dropped', icon: Undo2, cls: 'text-warn' },
  duplicate: { label: 'Repeat ignored', icon: Repeat2, cls: 'text-ink-2' },
} as const;

export function CallDetail() {
  const { callId } = useParams();
  const { calls, agents, lines, handoffs, settings } = useStore();
  const call = calls.find((c) => c.id === callId);
  const now = useNow(200);
  const [head, setHead] = useState<number | null>(null);
  const [playing, setPlaying] = useState(false);
  const live = call ? isLive(call, now) : false;

  useEffect(() => {
    if (!playing || !call) return;
    let prev = performance.now(), f = 0;
    const step = (t: number) => {
      const dt = (t - prev) * 4;
      prev = t;
      setHead((h) => { const n = (h ?? 0) + dt; if (n >= call.duration) { setPlaying(false); return null; } return n; });
      f = requestAnimationFrame(step);
    };
    f = requestAnimationFrame(step);
    return () => cancelAnimationFrame(f);
  }, [playing, call]);

  if (!call) return <NotFound what="call" />;
  const agent = agents.find((a) => a.id === call.agentId);
  const line = lines.find((l) => l.id === call.lineId);
  const handoff = handoffs.find((h) => h.id === call.handoffId);
  const at = live ? now - call.startedAt : (head ?? call.duration);
  const receipts = call.events.filter((e): e is Extract<CallEvent, { kind: 'tool' }> => e.kind === 'tool' && e.t <= at);

  return (
    <>
      <Link to="/app/calls" className="mb-4 inline-flex items-center gap-1.5 rounded text-ink-2 hover:text-ink"><ArrowLeft size={15} />Calls</Link>
      <header className="mb-6 flex flex-wrap items-start justify-between gap-x-6 gap-y-4">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold tracking-[-0.015em]">{live ? 'Call in progress' : call.topic}</h1>
          <p className="num mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-ink-2">
            {live ? <span className="inline-flex items-center gap-2 font-medium text-ink"><i className="lamp lamp-live ring-1 ring-ink/15" />Live, {clock(at)}</span> : <span className="font-medium text-ink">{OUTCOME_LABEL[call.outcome]}</span>}
            {agent && <Link to={`/app/agents/${agent.id}/releases`} className="inline-flex items-center gap-2 rounded hover:underline"><Plug cord={agent.cord} />{agent.name} release {call.version}</Link>}
            <span>{call.caller} to {line?.label ?? 'a removed number'}</span>
            {!live && <span>{when(call.startedAt)}</span>}
          </p>
        </div>
        {!live && <Button onClick={() => { if (!playing && head === null) setHead(0); setPlaying((p) => !p); }}>{playing ? <Pause /> : <Play />}{playing ? 'Pause' : head === null ? 'Replay at 4×' : 'Resume'}</Button>}
      </header>

      <Tape call={call} at={at} live={live} onSeek={live ? undefined : (t) => { setPlaying(false); setHead(t); }} />

      <div className="mt-9 grid grid-cols-1 items-start gap-x-12 gap-y-10 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <section>
          <h2 className="mb-3 text-lg font-semibold">What was said</h2>
          {settings.storeTranscripts || live ? <Transcript call={call} at={at} live={live} replaying={head !== null} /> : <p className="text-ink-2">Transcripts are switched off in <Link to="/app/settings" className="link">settings</Link>. Actions and outcomes are still recorded.</p>}
        </section>

        <div className="space-y-9">
          {handoff && !live && (
            <section>
              <h2 className="mb-2 text-lg font-semibold">Handed to the {handoff.destination.toLowerCase()}</h2>
              <p className="text-ink-2">{handoff.request}</p>
              <Link to={`/app/handoffs/${handoff.id}`} className="link mt-1 inline-block">{handoff.status === 'resolved' ? 'See how it ended' : 'Open handoff'}</Link>
            </section>
          )}
          <section>
            <h2 className="mb-2 text-lg font-semibold">Actions</h2>
            {!receipts.length ? <p className="text-ink-2">{live ? 'No tools used so far.' : 'No tools were used.'}</p> : (
              <ol className="divide-y divide-line border-y border-line">
                {receipts.map((e, i) => {
                  const o = TOOL_OUT[e.outcome];
                  return (
                    <li key={i} className="py-2.5">
                      <p className="flex items-center justify-between gap-3"><span className="font-medium">{toolById(e.toolId)?.name}</span><span className={cx('inline-flex items-center gap-1.5 text-sm font-medium', o.cls)}><o.icon size={14} aria-hidden />{o.label}</span></p>
                      <p className="text-ink-2">{e.detail}</p>
                      {e.key && <p className="font-mono text-xs text-ink-3">{e.key}</p>}
                    </li>
                  );
                })}
              </ol>
            )}
          </section>
          <Latency call={call} at={at} target={settings.targetMs} />
          <section className="text-sm text-ink-3">
            <p>This call stays on release {call.version}, even if the number is connected to another one.</p>
            <button type="button" className="mt-2 inline-flex items-center gap-1.5 rounded font-mono text-xs hover:text-ink" onClick={() => navigator.clipboard.writeText(call.id).then(() => toast('Call ID copied'), () => toast.error('Could not copy the call ID'))}>{call.id}<Copy size={12} aria-label="Copy call ID" /></button>
          </section>
        </div>
      </div>
    </>
  );
}

/** The call drawn to scale: who spoke, when they were cut off, and when a tool ran. */
export function Tape({ call, at, live, onSeek }: { call: Call; at: number; live: boolean; onSeek?: (t: number) => void }) {
  const span = live ? Math.max(60_000, Math.ceil(at / 30_000) * 30_000) : call.duration;
  const pct = (t: number) => `${(t / span) * 100}%`;
  const wide = useRef<HTMLDivElement>(null);
  const seek = (x: number) => { const r = wide.current!.getBoundingClientRect(); onSeek?.(Math.max(0, Math.min(call.duration - 1, ((x - r.left) / r.width) * span))); };
  const tick = span > 90_000 ? 30_000 : 15_000;
  const lanes: { name: string; kind: CallEvent['kind'] }[] = [{ name: 'Caller', kind: 'caller' }, { name: 'Agent', kind: 'agent' }, { name: 'Tools', kind: 'tool' }];
  return (
    <section aria-label="Call timeline" className="rounded-xl bg-panel px-4 py-4 text-panel-ink sm:px-5">
      <div className="grid grid-cols-[3.5rem_minmax(0,1fr)] gap-x-3">
        <div className="grid grid-rows-3 gap-1.5 self-start text-sm text-panel-ink-2">{lanes.map((l) => <span key={l.kind} className="flex h-9 items-center">{l.name}</span>)}</div>
        <div className="-mr-4 overflow-x-auto pr-4 sm:mr-0 sm:pr-0">
          <div ref={wide} className={cx('relative min-w-[34rem]', onSeek && 'cursor-pointer')} {...(onSeek && {
            role: 'slider', tabIndex: 0, 'aria-label': 'Position in call', 'aria-valuemin': 0, 'aria-valuemax': Math.round(call.duration / 1000), 'aria-valuenow': Math.round(at / 1000), 'aria-valuetext': clock(at),
            onPointerDown: (e: React.PointerEvent) => { e.currentTarget.setPointerCapture(e.pointerId); seek(e.clientX); },
            onPointerMove: (e: React.PointerEvent) => { if (e.buttons === 1) seek(e.clientX); },
            onKeyDown: (e: React.KeyboardEvent) => { if (e.key === 'ArrowRight') onSeek(Math.min(call.duration - 1, at + 2000)); if (e.key === 'ArrowLeft') onSeek(Math.max(0, at - 2000)); },
          })}>
            <div className="grid grid-rows-3 gap-1.5">
              {lanes.map((l) => (
                <div key={l.kind} className="relative h-9 rounded-md bg-panel-2/55">
                  {call.events.filter((e) => e.kind === l.kind && (!live || e.t <= at)).map((e, i) => {
                    const end = live ? Math.min(e.end, at) : e.end;
                    const past = e.t <= at;
                    if (e.kind === 'tool') return <Tip key={i} text={`${toolById(e.toolId)?.name}: ${TOOL_OUT[e.outcome].label.toLowerCase()}`}><span className={cx('absolute top-1.5 h-6 min-w-2.5 rounded transition-opacity duration-150', e.outcome === 'ok' ? 'bg-[oklch(0.78_0.13_158)]' : e.outcome === 'denied' ? 'bg-[oklch(0.70_0.17_28)]' : 'border-2 border-lamp bg-panel', !past && 'opacity-35')} style={{ left: pct(e.t), width: pct(e.end - e.t) }} /></Tip>;
                    if (e.kind !== 'caller' && e.kind !== 'agent') return null;
                    const words = e.text.split(/\s+/).length;
                    const nextAgent = call.events.find((x) => x.kind === 'agent' && x.t > e.t)?.t ?? span;
                    const cut = e.kind === 'agent' && e.heardWords ? Math.min(((e.end - e.t) / e.heardWords) * (words - e.heardWords), nextAgent - e.end - 400) : 0;
                    return (
                      <span key={i}>
                        <span title={e.text} className={cx('absolute top-1.5 h-6 rounded transition-opacity duration-150', e.kind === 'caller' ? 'bg-panel-ink' : 'bg-[oklch(0.70_0.085_208)]', !past && 'opacity-35')} style={{ left: pct(e.t), width: pct(Math.max(0, end - e.t)) }} />
                        {cut > 0 && (!live || at >= e.end) && <span title="Not heard by the caller" className={cx('hatch absolute top-1.5 h-6 rounded-r border border-[oklch(0.70_0.085_208)] text-[oklch(0.70_0.085_208)]', !past && 'opacity-35')} style={{ left: pct(e.end), width: pct(Math.min(cut, span - e.end)) }} />}
                      </span>
                    );
                  })}
                </div>
              ))}
            </div>
            <div className="num relative mt-1.5 h-4 text-xs text-panel-ink-2">{Array.from({ length: Math.floor(span / tick) + 1 }, (_, i) => i * tick).filter((t) => t < span * 0.97).map((t) => <span key={t} className="absolute" style={{ left: pct(t) }}>{clock(t)}</span>)}</div>
            {at < span && <span className="pointer-events-none absolute -top-1 bottom-4 w-0.5 rounded-full bg-lamp" style={{ left: pct(at) }} />}
          </div>
        </div>
      </div>
    </section>
  );
}

function Transcript({ call, at, live, replaying }: { call: Call; at: number; live: boolean; replaying: boolean }) {
  const events = call.events.filter((e) => e.t <= at);
  const end = useRef<HTMLLIElement>(null);
  const count = events.length;
  useEffect(() => { if (live || replaying) end.current?.scrollIntoView({ block: 'nearest' }); }, [count, live, replaying]);
  const row = (who: ReactNode, body: ReactNode, t: number, key: number, cls = '') => (
    <li key={key} className={cx('grid grid-cols-[3.25rem_minmax(0,1fr)] gap-x-3 py-2 sm:grid-cols-[3.25rem_minmax(0,1fr)_2.75rem]', (live || replaying) && 'arrive', cls)}>
      <span className="text-ink-3">{who}</span><div className="min-w-0 max-w-[62ch]">{body}</div><span className="num hidden text-right text-sm text-ink-3 sm:block">{clock(t)}</span>
    </li>
  );
  return (
    <ol aria-live={live ? 'polite' : undefined}>
      {events.map((e, i) => {
        if (e.kind === 'caller') return row('Caller', <p className="font-medium">{partial(e, at)}</p>, e.t, i);
        if (e.kind === 'agent') {
          const w = e.text.split(/\s+/);
          const cut = e.heardWords !== undefined && at >= e.end;
          return row('Agent', <>
            <p>{cut ? <>{w.slice(0, e.heardWords).join(' ')} <span className="text-ink-3 line-through">{w.slice(e.heardWords).join(' ')}</span></> : partial(e, at)}</p>
            {cut && <p className="text-sm text-warn">Interrupted here. The caller did not hear the rest.</p>}
            {e.source && at >= e.end && <p className="text-sm text-ink-3">From {toolById(e.source)?.name.toLowerCase() ?? e.source}</p>}
          </>, e.t, i);
        }
        if (e.kind === 'tool') { const o = TOOL_OUT[e.outcome]; return row(<span className="sr-only">Tool</span>, <p className="flex flex-wrap items-center gap-x-2 rounded-md bg-sunken px-3 py-1.5 text-sm"><o.icon size={14} className={o.cls} aria-hidden /><span className="font-medium">{toolById(e.toolId)?.name}</span><span className="text-ink-2">{e.detail}</span></p>, e.t, i); }
        return row(<span className="sr-only">Event</span>, <p className="text-sm text-ink-2">{e.text}</p>, e.t, i);
      })}
      <li ref={end} aria-hidden className="h-px" />
    </ol>
  );
}
const partial = (e: { text: string; t: number; end: number; heardWords?: number }, at: number) => {
  if (at >= e.end) return e.text;
  const w = e.text.split(/\s+/);
  return w.slice(0, Math.max(1, Math.ceil(((at - e.t) / (e.end - e.t)) * (e.heardWords ?? w.length)))).join(' ');
};

const STAGES: { key: keyof TurnLatency; label: string }[] = [
  { key: 'endpoint', label: 'Noticing they stopped' },
  { key: 'model', label: 'Thinking' },
  { key: 'tool', label: 'Tools' },
  { key: 'speech', label: 'Starting to speak' },
];

function Latency({ call, at, target }: { call: Call; at: number; target: number }) {
  const turns = useMemo(() => call.events.flatMap((e) => (e.kind === 'agent' && e.latency ? [{ t: e.t, l: e.latency }] : [])), [call]).filter((x) => x.t <= at);
  if (!turns.length) return null;
  const max = Math.max(target * 1.25, ...turns.map((x) => total(x.l)));
  const over = turns.filter((x) => total(x.l) > target).length;
  return (
    <section>
      <h2 className="text-lg font-semibold">Response time</h2>
      <p className="mb-3 text-ink-2">{over ? `${plural(over, 'reply', 'replies')} took longer than the ${secs(target)} target.` : `Every reply started within ${secs(target)}.`}</p>
      <div className="relative">
        <span aria-hidden className="absolute inset-y-0 z-10 border-l-[1.5px] border-dashed border-ink-2" style={{ left: `calc(2.75rem + (100% - 5.5rem) * ${target / max})` }} />
        <ul className="space-y-1">
          {turns.map((x, i) => (
            <Tip key={i} text={<span className="num block space-y-0.5">{STAGES.filter((s) => x.l[s.key]).map((s) => <span key={s.key} className="flex justify-between gap-5"><span>{s.label}</span><span>{x.l[s.key]} ms</span></span>)}</span>}>
              <li tabIndex={0} className="num grid grid-cols-[2.25rem_minmax(0,1fr)_2.25rem] items-center gap-2 rounded py-1 text-sm">
                <span className="text-ink-3">{clock(x.t)}</span>
                <span className="flex h-3 gap-0.5" style={{ width: `${(total(x.l) / max) * 100}%` }}>{STAGES.filter((s) => x.l[s.key]).map((s) => <span key={s.key} className="h-full last:rounded-r" style={{ flex: x.l[s.key], background: `var(--stage-${STAGES.indexOf(s) + 1})` }} />)}</span>
                <span className="text-right">{secs(total(x.l))}</span>
              </li>
            </Tip>
          ))}
        </ul>
      </div>
      <ul className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-2">{STAGES.map((s, i) => <li key={s.key} className="flex items-center gap-1.5"><span className="size-2.5 rounded-sm" style={{ background: `var(--stage-${i + 1})` }} />{s.label}</li>)}<li className="flex items-center gap-1.5"><span className="h-3 border-l-[1.5px] border-dashed border-ink-2" />Target {secs(target)}</li></ul>
      <p className="mt-2 text-xs text-ink-3">Simulated timings.</p>
    </section>
  );
}

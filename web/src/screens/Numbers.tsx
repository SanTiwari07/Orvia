import { Ellipsis, PhoneIncoming, Pencil, Unplug } from 'lucide-react';
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type PointerEvent as RPointerEvent } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router';
import { toast } from 'sonner';
import { findRelease, useStore } from '@/app/store';
import { isLive } from '@/domain/calls';
import type { Agent, PhoneLine, Release } from '@/domain/types';
import { Cord, type Point } from '@/ui/Cord';
import { btn, Button, cx, Empty, Field, Menu, Modal, PageHeader, Plug, plural, useNow, when } from '@/ui/kit';

const Socket = ({ className }: { className?: string }) => <span aria-hidden className={cx('block size-[26px] shrink-0 rounded-full border-2 border-panel-ink-2/60 bg-[oklch(0.17_0.03_215)] transition-colors duration-150', className)} />;

/** Newest three releases, plus any older one still answering a number. */
const offered = (a: Agent, lines: PhoneLine[]) => a.releases.filter((r, i) => i < 3 || lines.some((l) => l.releaseId === r.id));

export function Numbers() {
  const now = useNow(1000);
  const go = useNavigate();
  const [params, setParams] = useSearchParams();
  const { agents, lines, calls, settings, patch, renameLine, simulateCall } = useStore();
  const [line, setLine] = useState<string | null>(null);
  const [release, setRelease] = useState<string | null>(params.get('release'));
  const [drag, setDrag] = useState<{ lineId: string; at: Point; over: string | null } | null>(null);
  const [unplug, setUnplug] = useState<PhoneLine | null>(null);
  const [rename, setRename] = useState<PhoneLine | null>(null);
  const [choosing, setChoosing] = useState<PhoneLine | null>(null);
  const [pos, setPos] = useState<Record<string, Point>>({});
  const board = useRef<HTMLDivElement>(null);
  const jacks = useRef(new Map<string, HTMLElement>());

  const measure = useCallback(() => {
    const b = board.current?.getBoundingClientRect();
    if (!b) return;
    const out: Record<string, Point> = {};
    jacks.current.forEach((el, id) => { const r = el.getBoundingClientRect(); if (r.width) out[id] = { x: Math.round(r.left - b.left + r.width / 2), y: Math.round(r.top - b.top + r.height / 2) }; });
    setPos((p) => (JSON.stringify(p) === JSON.stringify(out) ? p : out));
  }, []);
  useLayoutEffect(measure, [measure, agents, lines]);
  useEffect(() => {
    const ro = new ResizeObserver(measure);
    if (board.current) ro.observe(board.current);
    document.fonts?.ready.then(measure);
    return () => ro.disconnect();
  }, [measure]);
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') { setLine(null); setRelease(null); setDrag(null); } };
    addEventListener('keydown', esc);
    return () => removeEventListener('keydown', esc);
  }, []);
  const jack = (id: string) => (el: HTMLElement | null) => { if (el) jacks.current.set(id, el); else jacks.current.delete(id); };

  const clear = () => { setLine(null); setRelease(null); setChoosing(null); if (params.size) setParams({}, { replace: true }); };
  const target = lines.find((l) => l.id === line);
  const chosen = findRelease(agents, release);
  const chosenAgent = agents.find((a) => a.id === chosen?.agentId);
  const ready = target && chosen && target.releaseId !== chosen.id;
  const current = findRelease(agents, target?.releaseId);
  const busy = target ? calls.filter((c) => c.lineId === target.id && isLive(c, now)).length : 0;
  const cordOf = (r?: Release) => `var(--cord-${agents.find((a) => a.id === r?.agentId)?.cord ?? 'teal'})`;

  const connect = () => {
    if (!target || !chosen || !chosenAgent) return;
    const before = target.releaseId;
    patch(target.id, chosen.id);
    toast.success(`${chosenAgent.name} release ${chosen.version} is answering ${target.number}`, { action: { label: 'Undo', onClick: () => patch(target.id, before) } });
    clear();
  };

  const point = (e: { clientX: number; clientY: number }): Point => { const b = board.current!.getBoundingClientRect(); return { x: e.clientX - b.left, y: e.clientY - b.top }; };
  const nearest = (p: Point): string | null => {
    let best: string | null = null, d = 60;
    for (const a of agents) for (const r of a.releases) { const j = pos[r.id]; if (!j) continue; const dist = Math.hypot((j.x - p.x) * 0.5, j.y - p.y); if (dist < d) { d = dist; best = r.id; } }
    return best;
  };
  const down = (l: PhoneLine) => (e: RPointerEvent<HTMLButtonElement>) => {
    if (e.button !== 0) return;
    const el = e.currentTarget, start = point(e);
    el.setPointerCapture(e.pointerId);
    let moved = false;
    const move = (ev: PointerEvent) => {
      const p = point(ev);
      if (!moved && Math.hypot(p.x - start.x, p.y - start.y) < 5) return;
      moved = true;
      setRelease(null);
      setLine(l.id);
      setDrag({ lineId: l.id, at: p, over: nearest(p) });
    };
    const up = (ev: PointerEvent) => {
      el.removeEventListener('pointermove', move);
      el.removeEventListener('pointerup', up);
      el.removeEventListener('pointercancel', up);
      if (moved) {
        const hit = ev.type === 'pointerup' ? nearest(point(ev)) : null;
        if (hit && hit !== l.releaseId) setRelease(hit);
        else setLine(null);
        setDrag(null);
        el.dataset.dragged = '1';
        setTimeout(() => delete el.dataset.dragged, 0);
      }
    };
    el.addEventListener('pointermove', move);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
  };

  const withReleases = agents.filter((a) => a.releases.length);
  const hint = drag ? 'Drop on a release' : target && !chosen ? `Choose a release for ${target.number}` : chosen && !target ? `Choose a number for ${chosenAgent?.name} release ${chosen.version}` : 'Drag from a number to a release, or select one and then the other';

  return (
    <>
      <PageHeader title="Numbers" lead="Plug a number into the release that should answer it. The change applies to new calls only." />

      <section aria-label="Patch bay" className="overflow-hidden rounded-xl bg-panel text-panel-ink">
        <p aria-live="polite" className={cx('hidden border-b border-panel-line px-6 py-3 md:block', (target || chosen) ? 'text-lamp' : 'text-panel-ink-2')}>{hint}</p>
        <div ref={board} className="relative grid select-none grid-cols-1 md:grid-cols-[minmax(0,17rem)_minmax(5rem,1fr)_minmax(0,19rem)] md:px-6 md:pb-12 md:pt-6">
          <ul className="flex flex-col md:justify-around md:gap-3">
            {lines.map((l) => {
              const r = findRelease(agents, l.releaseId);
              const a = agents.find((x) => x.id === r?.agentId);
              const n = calls.filter((c) => c.lineId === l.id && isLive(c, now)).length;
              const sel = line === l.id;
              return (
                <li key={l.id} className="flex items-center gap-1 border-b border-panel-line px-4 py-3 last:border-0 md:border-0 md:p-0">
                  <Menu trigger={<button type="button" aria-label={`Actions for ${l.number}`} className="btn btn-icon -ml-2 text-panel-ink-2 hover:text-panel-ink"><Ellipsis /></button>} items={[
                    { label: 'Simulate a call', icon: <PhoneIncoming />, disabled: !r, onSelect: () => { const id = simulateCall(l.id); if (id) go(`/app/calls/${id}`); } },
                    { label: 'Rename', icon: <Pencil />, onSelect: () => setRename(l) },
                    { label: 'Disconnect', icon: <Unplug />, danger: true, disabled: !r, onSelect: () => setUnplug(l) },
                  ]} />
                  <button type="button" aria-pressed={sel} onPointerDown={down(l)} onClick={(e) => { if (e.currentTarget.dataset.dragged) return; if (matchMedia('(max-width: 767px)').matches) { setChoosing(l); setLine(l.id); } else setLine(sel ? null : l.id); }}
                    className={cx('flex min-w-0 flex-1 items-center gap-3 rounded-lg py-2 pl-3 text-left transition-colors duration-150 md:touch-none md:cursor-grab md:pr-2 md:active:cursor-grabbing', sel ? 'bg-panel-2' : 'hover:bg-panel-2/60')}>
                    <span className="min-w-0 flex-1">
                      <span className="num flex items-center gap-2 font-semibold">{l.number}{n > 0 && <i className="lamp lamp-live !size-2" title={plural(n, 'live call')} />}</span>
                      <span className="block truncate text-sm text-panel-ink-2">{l.label}</span>
                      <span className="mt-1 flex min-w-0 items-center gap-2 md:hidden">{a && r ? <><Plug cord={a.cord} /><span className="min-w-0 truncate">{a.name}</span><span className="num text-panel-ink-2 shrink-0 whitespace-nowrap">v{r.version}</span></> : <span className="text-panel-ink-2">Not connected</span>}</span>
                    </span>
                    <span ref={jack(l.id)} className="hidden md:block"><Socket className={sel ? '!border-lamp' : ''} /></span>
                    <span className="pr-3 text-sm font-medium text-lamp md:hidden">{r ? 'Change' : 'Connect'}</span>
                  </button>
                </li>
              );
            })}
          </ul>

          <div aria-hidden className="hidden md:block" />

          <div className="hidden flex-col justify-around gap-5 md:flex">
            {!withReleases.length && <p className="text-panel-ink-2">No approved releases yet. An agent appears here once it passes the release gate.</p>}
            {withReleases.map((a) => (
              <div key={a.id}>
                <Link to={`/app/agents/${a.id}/releases`} className="mb-1 ml-11 block w-fit max-w-[calc(100%-2.75rem)] truncate rounded font-semibold hover:underline">{a.name}</Link>
                <ul>
                  {offered(a, lines).map((r) => {
                    const sel = release === r.id || drag?.over === r.id;
                    return (
                      <li key={r.id}>
                        <button type="button" aria-pressed={release === r.id} aria-label={`${a.name} release ${r.version}, ${r.note}`} onClick={() => setRelease(release === r.id ? null : r.id)} className={cx('flex w-full items-center gap-3 rounded-lg py-1.5 pl-1 pr-3 text-left transition-colors duration-150', sel ? 'bg-panel-2' : 'hover:bg-panel-2/60')}>
                          <span ref={jack(r.id)}><Socket className={sel || (target && !chosen) ? '!border-lamp' : ''} /></span>
                          <span className="num shrink-0 font-medium whitespace-nowrap">v{r.version}</span>
                          <span className="min-w-0 truncate text-sm text-panel-ink-2">{r.note}</span>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              </div>
            ))}
          </div>

          <svg aria-hidden className="pointer-events-none absolute inset-0 hidden h-full w-full overflow-visible md:block">
            {lines.map((l) => {
              const r = findRelease(agents, l.releaseId);
              const from = pos[l.id];
              if (!from || !r) return null;
              const held = drag?.lineId === l.id;
              const to = held ? (drag.over && pos[drag.over] ? pos[drag.over] : drag.at) : pos[r.id];
              const hover = held && drag.over ? findRelease(agents, drag.over) : undefined;
              return to && <Cord key={l.id} from={from} to={to} color={cordOf(hover ?? r)} held={held && !drag.over} faded={!held && !!ready && target.id === l.id} />;
            })}
            {drag && !lines.find((l) => l.id === drag.lineId)?.releaseId && pos[drag.lineId] && <Cord from={pos[drag.lineId]} to={drag.over && pos[drag.over] ? pos[drag.over] : drag.at} color={drag.over ? cordOf(findRelease(agents, drag.over)) : 'var(--panel-ink-2)'} held={!drag.over} />}
            {ready && !drag && pos[target.id] && pos[chosen.id] && <Cord key={`p-${target.id}-${chosen.id}`} from={pos[target.id]} to={pos[chosen.id]} color={cordOf(chosen)} dashed />}
          </svg>
        </div>

        {ready && !choosing && (
          <div role="status" className="arrive flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-t border-panel-line bg-panel-2 px-4 py-4 md:px-6">
            <p className="max-w-[60ch]">New calls to <strong className="num font-semibold">{target.number}</strong> will be answered by <strong className="font-semibold">{chosenAgent!.name} release {chosen.version}</strong>. {busy > 0 && current ? `${plural(busy, 'call')} in progress ${busy === 1 ? 'stays' : 'stay'} on release ${current.version}.` : 'No calls are in progress on this number.'}</p>
            <div className="flex gap-2"><Button variant="panel" onClick={clear}>Cancel</Button><Button variant="lamp" onClick={connect}>{current && current.agentId === chosen.agentId && current.version > chosen.version ? 'Roll back' : 'Connect'}</Button></div>
          </div>
        )}
      </section>

      {!withReleases.length && <div className="mt-6"><Empty title="Nothing to connect yet" action={<Link to="/app/agents" className={btn('primary')}>Go to agents</Link>}>Only approved releases can answer calls. Prepare an agent, pass the gate and approve it, then come back here.</Empty></div>}

      <section className="mt-10">
        <h2 className="mb-2 text-lg font-semibold">Changes</h2>
        <History />
      </section>

      <Modal open={!!choosing} onOpenChange={(o) => !o && clear()} title={choosing?.number ?? ''} description="Choose the release that answers new calls."
        footer={<><Button onClick={clear}>Cancel</Button><Button variant="primary" disabled={!ready} onClick={connect}>Connect</Button></>}>
        <div role="radiogroup" aria-label="Release" className="space-y-4">
          {withReleases.map((a) => (
            <div key={a.id}>
              <p className="mb-1 flex items-center gap-2 font-semibold"><Plug cord={a.cord} />{a.name}</p>
              {offered(a, lines).map((r) => {
                const on = (release ?? choosing?.releaseId) === r.id;
                return <button key={r.id} type="button" role="radio" aria-checked={on} onClick={() => setRelease(r.id)} className={cx('flex w-full items-baseline gap-3 rounded-lg px-3 py-2.5 text-left', on && 'bg-select')}><span className="num font-medium shrink-0 whitespace-nowrap">v{r.version}</span><span className="min-w-0 flex-1 text-ink-2">{r.note}</span>{choosing?.releaseId === r.id && <span className="text-sm text-ink-3">Now</span>}</button>;
              })}
            </div>
          ))}
        </div>
      </Modal>
      <Modal open={!!unplug} onOpenChange={(o) => !o && setUnplug(null)} title={`Disconnect ${unplug?.number}?`} description={`New callers will be sent to your fallback number, ${settings.fallbackLine || 'which is not set yet'}. Calls in progress are not affected.`}
        footer={<><Button onClick={() => setUnplug(null)}>Keep connected</Button><Button variant="danger" onClick={() => { const { id, releaseId, number } = unplug!; patch(id, null); setUnplug(null); toast(`${number} disconnected`, { action: { label: 'Undo', onClick: () => patch(id, releaseId) } }); }}>Disconnect</Button></>} />
      <Modal open={!!rename} onOpenChange={(o) => !o && setRename(null)} title="Rename number" footer={<><Button onClick={() => setRename(null)}>Cancel</Button><Button variant="primary" disabled={!rename?.label.trim()} onClick={() => { renameLine(rename!.id, rename!.label.trim()); setRename(null); }}>Rename</Button></>}>
        <Field label={`Label for ${rename?.number}`} htmlFor="line-label"><input id="line-label" className="input" value={rename?.label ?? ''} onChange={(e) => setRename({ ...rename!, label: e.target.value })} /></Field>
      </Modal>
    </>
  );
}

function History() {
  const { lines, agents } = useStore();
  const rows = lines.flatMap((l) => l.history.map((h) => ({ ...h, line: l }))).sort((a, b) => b.at - a.at).slice(0, 12);
  if (!rows.length) return <p className="text-ink-2">Every connection you make is recorded here.</p>;
  return (
    <ul className="divide-y divide-line border-y border-line">
      {rows.map((h, i) => {
        const r = findRelease(agents, h.releaseId);
        const a = agents.find((x) => x.id === r?.agentId);
        return (
          <li key={i} className="grid grid-cols-1 gap-x-6 py-2.5 sm:grid-cols-[10rem_minmax(0,1fr)_auto]">
            <span className="num font-medium">{h.line.number}</span>
            <span className="flex items-center gap-2">{a && r ? <><Plug cord={a.cord} />Connected to {a.name} v{r.version}</> : h.releaseId ? 'Connected to a deleted agent' : 'Disconnected'}</span>
            <span className="text-ink-3">{h.by}, {when(h.at)}</span>
          </li>
        );
      })}
    </ul>
  );
}

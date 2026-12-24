import { CircleAlert, Hand, PhoneOff, RotateCcw, SendHorizontal, Volume2, VolumeX } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { newSession, respond, type Decision, type Session } from '@/domain/conversation';
import { fill, toolById } from '@/domain/registry';
import type { AgentSpec } from '@/domain/types';
import { Button, cx, IconButton, Segmented, Toggle } from '@/ui/kit';
import { useAgent } from './AgentLayout';

type Msg = { id: number; who: 'caller' | 'agent' | 'note'; text: string; source?: string; spoken?: number; cut?: boolean };

const WORD_MS = 190;

function suggestions(s: AgentSpec, session: Session): string[] {
  const p = session.pending;
  if (p) {
    const tool = toolById(p.toolId)!;
    if (p.stage === 'verify') return ['94110'];
    if (p.stage === 'confirm') {
      const arg = tool.args.find((a) => a.type === 'choice');
      const other = arg?.options!.find((o) => o !== p.args[arg.id]);
      return ['Yes', other ? `Wait, I meant ${other}` : 'No, leave it', 'What time do you open?'];
    }
    const arg = tool.args.find((a) => a.id === p.asking);
    return arg?.options ?? [arg?.example ?? 'Never mind'];
  }
  if (session.last && toolById(session.last.toolId)?.effect === 'write') return ['Yes', 'Can I speak to a person?'];
  const asks: Record<string, string> = { check_availability: 'Do you have any free times this week?', book_slot: 'I would like to book an appointment', lookup_order: 'Can you check on my order?', create_ticket: 'I want to report a problem', request_callback: 'Can you arrange a callback?', check_entitlement: 'Can you check my account?', send_summary: 'Can you text me the details?' };
  return [
    ...s.grants.map((g) => asks[g.toolId]).slice(-2),
    s.facts[0] && `Can you tell me about ${s.facts[0].topic.toLowerCase()}?`,
    s.boundaries[0]?.keywords[0] && `I have a question about ${s.boundaries[0].keywords[0]}`,
    'Can I speak to a person?',
  ].filter((x): x is string => !!x);
}

export function TryIt() {
  const agent = useAgent();
  const [which, setWhich] = useState<'draft' | 'release'>('draft');
  const latest = agent.releases[0];
  const spec = which === 'release' && latest ? latest.spec : agent.draft;
  const [run, setRun] = useState(0);
  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <p className="max-w-[60ch] text-ink-2">Type what a caller might say. This is a local rehearsal with fixed rules, not a phone call or a language model.</p>
        {latest && <Segmented label="Version to try" value={which} onChange={setWhich} options={[{ value: 'draft', label: 'Draft' }, { value: 'release', label: `Release ${latest.version}` }]} />}
      </div>
      <Rehearsal key={`${which}-${run}`} spec={spec} onRestart={() => setRun((r) => r + 1)} />
    </>
  );
}

function Rehearsal({ spec, onRestart }: { spec: AgentSpec; onRestart: () => void }) {
  const [msgs, setMsgs] = useState<Msg[]>([{ id: 0, who: 'agent', text: spec.greeting, spoken: 0 }]);
  const [session, setSession] = useState<Session>(newSession);
  const [log, setLog] = useState<(Decision & { id: number })[]>([]);
  const [text, setText] = useState('');
  const [fault, setFault] = useState(false);
  const [voice, setVoice] = useState(false);
  const ids = useRef(1);
  const scroller = useRef<HTMLDivElement>(null);
  const last = msgs.at(-1)!;
  const speaking = last.who === 'agent' && !last.cut && (last.spoken ?? 0) < last.text.split(' ').length;

  // Speech arrives word by word so there is something to interrupt.
  useEffect(() => {
    if (!speaking) return;
    const t = setTimeout(() => setMsgs((m) => m.map((x, i) => (i === m.length - 1 ? { ...x, spoken: (x.spoken ?? 0) + 1 } : x))), WORD_MS);
    return () => clearTimeout(t);
  }, [speaking, last.spoken, last.id]);
  useEffect(() => {
    if (!voice || last.who !== 'agent' || !('speechSynthesis' in window)) return;
    speechSynthesis.cancel();
    speechSynthesis.speak(new SpeechSynthesisUtterance(last.text));
    return () => speechSynthesis.cancel();
    // eslint-disable-next-line
  }, [last.id, voice]);
  useEffect(() => { scroller.current?.scrollTo({ top: scroller.current.scrollHeight }); }, [msgs.length, last.spoken]);

  const interrupt = () => { if ('speechSynthesis' in window) speechSynthesis.cancel(); setMsgs((m) => m.map((x, i) => (i === m.length - 1 ? { ...x, cut: true } : x))); };
  const say = (t: string) => {
    if (!t.trim() || session.ended) return;
    const unheard = last.who === 'agent' && (last.spoken ?? 0) < last.text.split(' ').length * 0.6;
    const r = respond(spec, session, t, { fault: fault ? 'timeout' : undefined, unheard });
    setMsgs((m) => [
      ...m.map((x, i) => (i === m.length - 1 && speaking ? { ...x, cut: true } : x)),
      { id: ids.current++, who: 'caller', text: t.trim() },
      { id: ids.current++, who: 'agent', text: r.text, source: r.source, spoken: 0 },
      ...(r.handoff ? [{ id: ids.current++, who: 'note' as const, text: `Handed over. Reason: ${r.handoff.toLowerCase()}.` }] : []),
    ]);
    if (r.handoff) setMsgs((m) => m.map((x) => (x.who === 'agent' && x.spoken === 0 && x.text === r.text ? { ...x, spoken: 999 } : x)));
    setLog((l) => [...r.decisions.map((d) => ({ ...d, id: ids.current++ })).reverse(), ...l]);
    setSession(r.session);
    setText('');
  };

  const p = session.pending;
  return (
    <div className="grid grid-cols-1 items-stretch gap-6 lg:grid-cols-[minmax(0,1fr)_21rem]">
      <section aria-label="Conversation" className="sheet-surface flex h-[36rem] max-h-[78dvh] flex-col overflow-hidden">
        <div className="flex items-center gap-2 border-b border-line px-4 py-2">
          <i className={cx('lamp', session.ended ? '!bg-line-strong' : 'ring-1 ring-ink/15')} aria-hidden />
          <span className="flex-1 font-medium">{session.ended ? 'With a person now' : speaking ? 'Agent speaking' : 'Listening'}</span>
          <IconButton label={voice ? 'Mute voice' : 'Read replies aloud'} aria-pressed={voice} onClick={() => setVoice((v) => !v)}>{voice ? <Volume2 /> : <VolumeX />}</IconButton>
          <IconButton label="Start again" onClick={onRestart}><RotateCcw /></IconButton>
        </div>
        <div ref={scroller} role="log" aria-live="polite" tabIndex={0} className="min-h-0 flex-1 space-y-3 overflow-y-auto px-4 py-5">
          {msgs.map((m) => {
            if (m.who === 'note') return <p key={m.id} className="flex items-center gap-2 pt-2 text-ink-2"><PhoneOff size={14} aria-hidden />{m.text}</p>;
            const w = m.text.split(' ');
            const heard = m.who === 'agent' ? w.slice(0, m.spoken).join(' ') : m.text;
            const rest = m.who === 'agent' ? w.slice(m.spoken).join(' ') : '';
            return (
              <div key={m.id} className={cx('flex', m.who === 'caller' && 'justify-end')}>
                <div className={cx('max-w-[85%] rounded-2xl px-3.5 py-2 sm:max-w-[75%]', m.who === 'caller' ? 'rounded-br-md bg-primary text-on-primary' : 'rounded-bl-md bg-sunken')}>
                  <span className="sr-only">{m.who === 'caller' ? 'Caller: ' : 'Agent: '}</span>
                  <p>{heard}{rest && (m.cut ? <> <span className="text-ink-3 line-through">{rest}</span></> : <span className="opacity-0" aria-hidden> {rest}</span>)}</p>
                  {m.cut && rest && <p className="mt-0.5 text-xs text-ink-2">Interrupted. The caller never heard the rest.</p>}
                  {m.source && !rest && <p className="mt-0.5 text-xs text-ink-2">From {toolById(m.source)?.name.toLowerCase() ?? m.source}</p>}
                </div>
              </div>
            );
          })}
        </div>
        <div className="border-t border-line p-3">
          {session.ended ? <Button onClick={onRestart} className="w-full"><RotateCcw />Start another call</Button> : (
            <>
              <div className="mb-2.5 flex gap-1.5 overflow-x-auto pb-0.5">
                {speaking && <Button className="!h-8" onClick={interrupt}><Hand />Interrupt</Button>}
                {suggestions(spec, session).map((x) => <Button key={x} variant="quiet" className="!h-8 border-line pointer-coarse:!h-10" onClick={() => say(x)}>{x}</Button>)}
              </div>
              <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); say(text); }}>
                <input aria-label="Say something as the caller" className="input" value={text} onChange={(e) => setText(e.target.value)} placeholder="Say something as the caller" autoComplete="off" />
                <button type="submit" aria-label="Send" disabled={!text.trim()} className="btn btn-primary btn-icon"><SendHorizontal /></button>
              </form>
            </>
          )}
        </div>
      </section>

      <aside aria-label="Tool gateway" className="flex max-h-[78dvh] flex-col gap-4 overflow-y-auto rounded-xl bg-panel p-5 text-panel-ink lg:h-[36rem]">
        <div>
          <h2 className="text-lg font-semibold">Behind the call</h2>
          <p className="text-panel-ink-2">What the agent asked to do, and what was allowed.</p>
        </div>
        <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
          <dt className="text-panel-ink-2">Waiting on</dt><dd>{p ? (p.stage === 'confirm' ? 'Caller’s yes' : p.stage === 'verify' ? 'Verification' : 'A detail') : 'Nothing'}</dd>
          <dt className="text-panel-ink-2">Request</dt><dd>{p ? fill(toolById(p.toolId)!.name, p.args) : 'None'}</dd>
          <dt className="text-panel-ink-2">Revision</dt><dd className="num">{session.revision}</dd>
          <dt className="text-panel-ink-2">Changes made</dt><dd className="num">{session.receipts.size}</dd>
        </dl>
        <label className="flex items-center justify-between gap-3 border-y border-panel-line py-3"><span>Make tools time out</span><Toggle label="Make tools time out" checked={fault} onChange={setFault} /></label>
        {!log.length ? <p className="text-panel-ink-2">No tool requests yet. Ask for something the agent can do, or something it can’t.</p> : (
          <ol className="space-y-4">
            {log.map((d) => <DecisionCard key={d.id} d={d} />)}
          </ol>
        )}
      </aside>
    </div>
  );
}

const OUT: Record<string, string> = { ok: 'Done', denied: 'Refused', timeout: 'No reply', cancelled: 'Dropped', duplicate: 'Repeat ignored', needs_confirmation: 'Waiting for yes' };

function DecisionCard({ d }: { d: Decision }) {
  return (
    <li className="arrive">
      <p className="flex items-baseline justify-between gap-3"><span className="font-medium">{toolById(d.toolId)?.name}</span><span className={cx('text-sm', d.result.outcome === 'ok' ? 'text-[oklch(0.84_0.12_158)]' : d.result.outcome === 'needs_confirmation' ? 'text-lamp' : 'text-[oklch(0.80_0.11_30)]')}>{OUT[d.result.outcome]}</span></p>
      {Object.keys(d.args).length > 0 && <p className="text-sm text-panel-ink-2">{Object.values(d.args).join(', ')}</p>}
      <GatewaySteps steps={d.result.steps} waiting={d.result.outcome === 'needs_confirmation'} />
      <p className="mt-1.5 flex gap-1.5 text-sm">{d.result.outcome !== 'ok' && <CircleAlert size={14} className="mt-[3px] shrink-0 text-panel-ink-2" aria-hidden />}{d.result.detail}</p>
    </li>
  );
}

function GatewaySteps({ steps, waiting }: { steps: Decision['result']['steps']; waiting: boolean }) {
  return (
    <ol className="mt-1.5 flex gap-1" aria-label="Gateway checks">
      {steps.map((s) => (
        <li key={s.label} title={`${s.label}: ${s.note}`} className={cx('h-1.5 flex-1 rounded-full', s.state === 'pass' ? 'bg-[oklch(0.78_0.13_158)]' : s.state === 'fail' ? (waiting ? 'bg-lamp' : 'bg-[oklch(0.72_0.16_30)]') : 'bg-panel-line')}><span className="sr-only">{s.label}: {s.state === 'skip' ? 'not reached' : s.state}. </span></li>
      ))}
    </ol>
  );
}

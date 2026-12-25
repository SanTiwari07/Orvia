import { Captions as CaptionsIcon, CaptionsOff, Grid3x3, Mic, MicOff, PhoneOff, X } from 'lucide-react';
import { AnimatePresence } from 'motion/react';
import * as m from 'motion/react-m';
import { Dialog as D, Popover } from 'radix-ui';
import { useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { brand } from '@/brand';
import { Symbol } from '@/ui/Logo';
import { Shapes } from '@/ui/Shapes';
import { Waveform } from '@/ui/Waveform';
import { Button, cx } from '@/ui/kit';
import { TwilioCall } from './twilioCall';
import { Call, supported, type Talk, type CallState, type Line, type Trouble } from './call';

export interface Preview { open: boolean; why: string; practice: boolean; voice: string; twilio?: boolean; dictation?: boolean }
export interface Callee { name: string; role: string; number: string | null }

const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;

function Timer({ from }: { from: number }) {
  const [, tick] = useState(0);
  useEffect(() => { const id = setInterval(() => tick((n) => n + 1), 250); return () => clearInterval(id); }, []);
  return <span className="tabular-nums" role="timer">{clock(Math.max(0, (performance.now() - from) / 1000))}</span>;
}

// Before the call -------------------------------------------------------------------------------------

const HELP: Record<Trouble, { title: string; steps: string[] }> = {
  refused: { title: 'Your browser blocked the microphone', steps: ['Select the icon at the left end of the address bar.', 'Set Microphone to Allow.', 'Come back here and try again. If it stays blocked, check that your computer’s privacy settings let this browser use the microphone.'] },
  missing: { title: 'No microphone was found', steps: ['Connect a microphone or a headset.', 'Check that it’s chosen in your computer’s sound settings.', 'Try again.'] },
  busy: { title: 'Your microphone is in use', steps: ['Close other apps that may be using it, such as a video call.', 'Try again.'] },
  unsupported: { title: 'This browser can’t make calls', steps: ['Open this page in a recent version of Chrome, Edge, Safari or Firefox.'] },
};

function Help({ trouble, agent }: { trouble: Trouble; agent: Callee }) {
  const { title, steps } = HELP[trouble];
  return (
    <div role="alert">
      <h2 className="call-title">{title}</h2>
      <ol className="mt-5 list-decimal space-y-3 pl-5 text-lg text-ink-2 marker:font-semibold marker:text-ink">{steps.map((s) => <li key={s} className="pl-1.5">{s}</li>)}</ol>
      {agent.number && <p className="mt-6 text-lg">You can also call {agent.name} on <a className="link whitespace-nowrap" href={`tel:${agent.number.replace(/[^+\d]/g, '')}`}>{agent.number}</a>.</p>}
    </div>
  );
}

function Before({ agent, preview, visitor, asking }: { agent: Callee; preview: Preview; visitor: boolean; asking: boolean }) {
  const [allowed, setAllowed] = useState(false);
  useEffect(() => { navigator.permissions?.query({ name: 'microphone' as PermissionName }).then((p) => setAllowed(p.state === 'granted'), () => {}); }, []);
  if (asking && !allowed) {
    return (
      <div role="status">
        <h2 className="call-title">Choose Allow in your browser’s message</h2>
        <p className="mt-4 text-lg text-ink-2">{agent.name} can’t hear you without the microphone. It’s switched off again when the call ends.</p>
      </div>
    );
  }
  return (
    <div>
      <h2 className="call-title">This is a test. Please don’t share real personal details.</h2>
      <div className="mt-5 max-w-[46ch] space-y-3 text-lg text-ink-2">
        {preview.practice
          ? <p>In practice mode both sides are scripted. When you speak, {agent.name} hears the next line of the script, whatever you say. Nothing leaves this computer.</p>
          : <p>Talk as you would on the phone, and cut in whenever you like. Outside services turn your speech into words and write the replies, so they receive what you say. The sound isn’t recorded{visitor ? ', and the words are deleted when the call ends' : ''}.</p>}
        {!allowed && <p>Your browser will ask to use your microphone.</p>}
      </div>
    </div>
  );
}

// During the call -------------------------------------------------------------------------------------

/** What is said, as it is said. For reading only. */
function Words({ s, agent }: { s: CallState; agent: string }) {
  const box = useRef<HTMLDivElement>(null);
  const following = useRef(true);
  const now = s.words.hearing ? { who: 'caller', text: s.words.hearing } : s.words.reply ? { who: 'agent', text: s.heard } : null;
  const lines = now?.text ? [...s.words.lines, now] : s.words.lines;
  const last = lines.at(-1);
  useLayoutEffect(() => { const b = box.current; if (b && following.current) b.scrollTop = b.scrollHeight; }, [lines.length, last?.text]);
  return (
    <div ref={box} role="region" aria-label="Captions" tabIndex={0} className="call-lines" onScroll={(e) => { const b = e.currentTarget; following.current = b.scrollHeight - b.scrollTop - b.clientHeight < 40; }}>
      {/* Lines already there when this opens stand still. Each new one arrives. */}
      <AnimatePresence initial={false}>
      {lines.map((l, i) => (
        <m.p key={i} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className={cx('call-line', i === lines.length - 1 && 'call-line-now')}>
          <span className="call-speaker">{l.who === 'agent' ? <><img src={brand.logo.oneColour} width="16" height="16" alt="" />{agent}</> : 'You'}</span>
          {l.text}
        </m.p>
      ))}
      </AnimatePresence>
    </div>
  );
}

function Control({ label, does, className, children, ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { label: string; does?: string }) {
  return <button type="button" aria-label={does} {...p} className="call-control"><span className={cx('control', className)}>{children}</span>{label}</button>;
}

function Keypad({ press }: { press: (digit: string) => void }) {
  return (
    <Popover.Root>
      <Popover.Trigger asChild><Control label="Keypad"><Grid3x3 /></Control></Popover.Trigger>
      <Popover.Portal>
        <Popover.Content side="top" sideOffset={12} collisionPadding={16} aria-label="Keypad" className="pop z-[60] grid grid-cols-3 gap-2.5 rounded-[22px] border border-line bg-surface p-4 shadow-2">
          {[...'123456789*0#'].map((d) => <button key={d} type="button" aria-label={{ '*': 'Star', '#': 'Hash' }[d] ?? d} onClick={() => press(d)} className="call-key">{d}</button>)}
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}

// The screen ------------------------------------------------------------------------------------------

const SAID = { before: '', asking: 'Waiting for your microphone', ringing: 'Ringing', talking: 'Connected', lost: 'Reconnecting', ended: 'Call ended' };

export function CallScreen({ agent, line, preview, close }: { agent: Callee; line: Line; preview: Preview; close: () => void }) {
  const [call] = useState<Talk>(() => (preview.twilio ? new TwilioCall(line) : new Call(line)));
  const s = useSyncExternalStore(call.watch, call.read);
  const [captions, setCaptions] = useState(true);
  const [unable] = useState(() => !supported());
  const screen = useRef<HTMLDivElement>(null);
  const main = useRef<HTMLButtonElement>(null);
  useEffect(() => () => call.close(), [call]);

  const busy = s.phase === 'asking' || s.phase === 'ringing' || s.phase === 'talking' || s.phase === 'lost';
  const trouble = unable ? 'unsupported' : s.trouble;
  // The button that was pressed goes away, so the keyboard goes to the screen, or to the next main button.
  useEffect(() => { if (s.phase === 'ringing') screen.current?.focus(); else if (s.phase === 'ended' || s.trouble) main.current?.focus(); }, [s.phase, s.trouble]);

  const doing = s.phase === 'ringing' ? 'Ringing' : s.phase === 'lost' ? 'Trying to reconnect' : s.phase === 'talking' ? (s.speaking ? `${agent.name} is speaking` : s.muted ? 'You’re muted' : 'Listening') : s.phase === 'ended' ? (s.ended!.seconds ? `Lasted ${clock(s.ended!.seconds)}` : '') : '';
  // Whose turn it is, shown by the ring around the symbol and the colour of the waveform.
  const voice = s.phase !== 'talking' ? undefined : s.speaking ? 'agent' : s.muted ? undefined : 'caller';
  const stage = trouble ? 'help' : s.phase === 'before' || s.phase === 'asking' ? s.phase : s.phase === 'ended' ? 'ended' : captions ? 'words' : 'alone';
  let words: ReactNode;
  if (trouble) words = <Help trouble={trouble} agent={agent} />;
  else if (s.phase === 'before' || s.phase === 'asking') words = <Before agent={agent} preview={preview} visitor={line.path === '/demo'} asking={s.phase === 'asking'} />;
  else if (s.phase === 'ended') words = <><div><h2 className="call-title">{s.ended!.text}</h2>{s.ended!.result && <p className="mt-2 text-lg text-ink-2">{s.ended!.result.replace(/[^.]$/, '$&.')}</p>}</div>{captions && s.words.lines.length > 0 && <Words s={s} agent={agent.name} />}</>;
  else if (captions) words = <Words s={s} agent={agent.name} />;

  return (
    <D.Root open onOpenChange={(open) => { if (!open && !busy) close(); }}>
      <D.Portal>
        <D.Content ref={screen} tabIndex={-1} aria-describedby={undefined} onOpenAutoFocus={(e) => { e.preventDefault(); (main.current ?? screen.current)?.focus(); }} onInteractOutside={(e) => e.preventDefault()} className="call-screen">
          <header className="flex min-h-16 items-center justify-between gap-4">
            <p className="flex flex-wrap items-center gap-x-3 gap-y-1 font-semibold">{preview.twilio ? 'Call from your browser' : 'Preview call'} <span className="rounded-full bg-primary-soft px-2.5 py-0.5 text-sm font-medium text-primary-active">{preview.practice ? 'Practice, scripted' : preview.voice}</span></p>
            {!busy && <D.Close className="btn btn-quiet -mr-4"><X />Close</D.Close>}
          </header>

          <m.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.36 }} className={cx('call-stage', !words && 'call-stage-alone')}>
            <div className="call-back"><Shapes className="call-shapes" /><div className="call-card" /></div>

            <div className="call-who">
              <p className="call-top">
                <span className="flex items-center gap-2.5"><i className={cx('size-2.5 rounded-full', s.phase === 'talking' ? 'bg-[#18b981]' : s.phase === 'lost' ? 'bg-warn' : 'bg-[#a6adc0]')} />{SAID[s.phase] || 'Ready to call'}</span>
                {(s.phase === 'talking' || s.phase === 'lost') && <Timer from={s.startedAt} />}
              </p>
              <div data-voice={voice} className={cx('rings', s.phase === 'ringing' && 'rings-ringing')}><Symbol size={92} /></div>
              <div className="call-name"><D.Title className="text-xl font-bold leading-snug tracking-[-0.02em]">{agent.name}</D.Title><p className="text-ink-2 first-letter:uppercase">{agent.role}</p></div>
            </div>

            <m.div key={stage} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="call-side">{words}</m.div>

            <div className="call-sound">
              <Waveform read={call.level} active={s.phase === 'talking'} caller={voice === 'caller'} className="h-11" />
              <p className="mt-1.5 h-6 text-center text-sm font-medium text-ink-2"><m.span key={doing} initial={{ opacity: 0 }} animate={{ opacity: 1 }}>{doing}</m.span></p>
              {s.notice && busy && <p role="status" className="text-balance text-center text-sm font-medium text-warn">{s.notice}</p>}
            </div>

            <div className="call-controls">
              {s.phase === 'talking' || s.phase === 'lost' || s.phase === 'ringing' ? <>
                <Control label={s.muted ? 'Unmute' : 'Mute'} onClick={() => call.mute(!s.muted)} className={s.muted ? 'control-on' : ''}>{s.muted ? <MicOff /> : <Mic />}</Control>
                <Keypad press={(d) => call.press(d)} />
                <Control label="Captions" does={captions ? 'Hide captions' : 'Show captions'} onClick={() => setCaptions(!captions)}>{captions ? <CaptionsIcon /> : <CaptionsOff />}</Control>
                <Control label="End call" onClick={() => call.end()} className="control-end"><PhoneOff /></Control>
              </> : <Button ref={main} variant="primary" className="btn-lg w-full" aria-disabled={s.phase === 'asking' || trouble === 'unsupported'} onClick={() => { if (s.phase !== 'asking' && trouble !== 'unsupported') void call.start(); }}>
                {s.phase === 'ended' ? 'Call again' : s.trouble ? 'Try again' : s.phase === 'asking' ? 'Waiting for your microphone' : 'Start call'}
              </Button>}
            </div>
          </m.div>
          <p role="status" className="sr-only">{SAID[s.phase]}</p>
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}

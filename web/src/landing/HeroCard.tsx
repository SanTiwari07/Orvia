import { AudioLines, CalendarClock, CircleCheck, CircleX, Pause, Play, RotateCcw, SkipForward } from 'lucide-react';
import { useSpring } from 'motion/react';
import * as m from 'motion/react-m';
import { useEffect, useImperativeHandle, useRef, type Ref } from 'react';
import { brand } from '@/brand';
import { Symbol } from '@/ui/Logo';
import { Waveform } from '@/ui/Waveform';
import { cx, IconButton } from '@/ui/kit';
import { useCalm } from '@/ui/motion';
import { lines, type Booking } from './demoCall';
import { voice } from './ribbon/voice';
import { useDemoCall } from './useDemoCall';

const LEAN = { stiffness: 110, damping: 21 }; // settles without swinging past

export interface DemoHandle { watch: () => void }

const SLIP = {
  checking: { icon: CalendarClock, note: 'Checking times', tone: 'text-primary' },
  cancelled: { icon: CircleX, note: 'Request dropped', tone: 'text-bad' },
  confirming: { icon: CalendarClock, note: 'Waiting for a yes', tone: 'text-primary' },
  booked: { icon: CircleCheck, note: 'Booked', tone: 'text-good' },
};

function Slip({ booking }: { booking: Booking | null }) {
  const s = booking && SLIP[booking.state];
  const Icon = s?.icon ?? AudioLines;
  return (
    <div className="slip">
      <div key={booking ? `${booking.day}${booking.state}` : 'none'} data-state={booking?.state} className="slip-in flex items-center gap-3">
        <Icon size={24} aria-hidden className={cx('slip-icon shrink-0', s?.tone ?? 'text-primary')} />
        <div className="leading-tight">
          <p className="text-base font-semibold"><span className={cx(booking?.state === 'cancelled' && 'struck')}>{booking ? `${booking.day}${booking.time ? `, ${booking.time}` : ''}` : 'Listening'}</span></p>
          <p className="text-sm text-ink-2">{s?.note ?? 'No request yet'}</p>
        </div>
      </div>
    </div>
  );
}

/** Which of the three moments beside the card is happening now. */
const momentOf = (b: Booking | null) => (b?.state === 'booked' ? 2 : !b || (b.day === 'Tuesday' && b.state === 'checking') ? 0 : 1);

export function HeroCard({ ref, onMoment }: { ref: Ref<DemoHandle>; onMoment: (moment: number) => void }) {
  const card = useRef<HTMLDivElement>(null);
  const demo = useDemoCall(card);
  const { now, running } = demo;
  const state = now.booking?.state;
  useEffect(() => onMoment(momentOf(now.booking)), [now.booking, onMoment]);
  useEffect(() => { if (running && (state === 'cancelled' || state === 'booked')) voice.moments++; }, [state, running]);
  useEffect(() => {
    voice.speaker = running ? now.speaker : null;
    voice.loudness = () => Math.min(1, demo.level(20, 45) * 0.6 + demo.level(24, 45) * 0.6);
    return () => { voice.speaker = null; };
  }, [running, now.speaker, demo.level]);
  // The card leans up to two degrees towards the pointer, on a soft spring, on top of its slow turn with the scroll.
  const calm = useCalm();
  const rotateX = useSpring(0, LEAN), rotateY = useSpring(0, LEAN);
  useEffect(() => {
    if (calm || !matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    const lean = (e: PointerEvent) => { rotateX.set((0.5 - e.clientY / innerHeight) * 4); rotateY.set((e.clientX / innerWidth - 0.5) * 4); };
    const rest = () => { rotateX.set(0); rotateY.set(0); };
    addEventListener('pointermove', lean, { passive: true });
    document.documentElement.addEventListener('pointerleave', rest);
    return () => { removeEventListener('pointermove', lean); document.documentElement.removeEventListener('pointerleave', rest); rest(); };
  }, [calm, rotateX, rotateY]);
  useImperativeHandle(ref, () => ({
    watch: () => {
      document.getElementById('call')?.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      demo.replay();
    },
  }));

  const ended = now.phase === 'ended';
  return (
    <div className="stage" data-ribbon="card">
      <div className="card-enter">
        <m.div style={{ rotateX, rotateY }} className="card-lean">
        <div className="card-turn">
          <div ref={card} role="group" aria-label="Demo call" className="call-card">
            <div className="flex items-center justify-between text-sm font-medium">
              <span className="flex items-center gap-2.5"><i className={cx('size-2.5 rounded-full', demo.playing ? 'bg-[#18b981]' : 'bg-[#a6adc0]')} />Demo call</span>
              <span className="tabular-nums">{now.clock}</span>
            </div>

            <div data-voice={ended ? 'ended' : (running && now.speaker) || undefined} className={cx('rings', now.phase === 'ringing' && demo.running && 'rings-ringing')}><Symbol size={92} /></div>
            <p className="text-center text-xl font-bold leading-snug tracking-[-0.02em]">Maya</p>
            <p className="text-center text-ink-2">Front desk, Glow Hair Salon</p>

            <Waveform read={demo.level} active={demo.running} caller={now.speaker === 'caller'} className="mt-4 h-11" />

            <div aria-hidden className="mt-3 h-[5.6rem] text-center">
              {now.phase === 'ringing' && <p className="pt-3 text-ink-2">{demo.playing ? 'Ringing' : 'Ready to play'}</p>}
              {now.phase === 'talking' && (
                <>
                  <p key={now.line} className="caption-in mb-0.5 flex h-6 items-center justify-center gap-1.5 text-sm font-semibold text-ink-2">
                    {lines[now.line].who === 'agent' ? <><img src={brand.logo.oneColour} width="16" height="16" alt="" />Maya</> : 'Caller'}
                  </p>
                  <p className="text-balance leading-[1.4]">{now.text}</p>
                </>
              )}
              {ended && <p className="caption-in px-2 pt-3"><b className="font-semibold">One booking saved.</b><br />Tuesday was dropped the moment Riya changed her mind.</p>}
            </div>

            <div className="mt-3 flex items-center justify-center gap-5">
              <IconButton label="Start again" onClick={demo.replay} className="control"><RotateCcw /></IconButton>
              {demo.playing
                ? <IconButton label="Pause" onClick={demo.pause} className="control control-main"><Pause fill="currentColor" strokeWidth={0} /></IconButton>
                : <IconButton label={ended ? 'Play again' : 'Play'} onClick={demo.play} className="control control-main"><Play fill="currentColor" strokeWidth={0} /></IconButton>}
              <IconButton label="Skip to the result" onClick={demo.skip} aria-disabled={ended} className="control"><SkipForward /></IconButton>
            </div>
          </div>
          <Slip booking={now.booking} />
        </div>
        </m.div>
      </div>

      <ol className="sr-only" aria-label="What is said in the demo call">
        {lines.map((l) => <li key={l.start}>{l.who === 'agent' ? 'Maya' : 'Caller'}: {l.text}{l.cutOff && ' (interrupted)'}</li>)}
      </ol>
    </div>
  );
}

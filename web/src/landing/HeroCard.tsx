import { AudioLines, CalendarClock, CircleCheck, CircleX, Pause, Play, RotateCcw, SkipForward } from 'lucide-react';
import { useImperativeHandle, useRef, type Ref } from 'react';
import { brand } from '@/brand';
import { Symbol } from '@/ui/Logo';
import { Waveform } from '@/ui/Waveform';
import { cx, IconButton } from '@/ui/kit';
import { level, lines, type Booking } from './demoCall';
import { useDemoCall } from './useDemoCall';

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
      <div key={booking ? `${booking.day}${booking.state}` : 'none'} className="slip-in flex items-center gap-3">
        <Icon size={24} aria-hidden className={cx('shrink-0', s?.tone ?? 'text-primary')} />
        <div className="leading-tight">
          <p className={cx('text-base font-semibold', booking?.state === 'cancelled' && 'line-through decoration-2')}>{booking ? `${booking.day}${booking.time ? `, ${booking.time}` : ''}` : 'Listening'}</p>
          <p className="text-sm text-ink-2">{s?.note ?? 'No request yet'}</p>
        </div>
      </div>
    </div>
  );
}

/** Faint bars that carry the sound past the edges of the card. */
function Echo({ side }: { side: 'left' | 'right' }) {
  const bars = 22;
  return (
    <svg className={`echo echo-${side}`} viewBox="0 0 220 90" aria-hidden>
      {Array.from({ length: bars }, (_, i) => {
        const h = 6 + 78 * level(4.6, i + 9, 40);
        return <rect key={i} x={i * 10 + 3} y={45 - h / 2} width="4" height={h} rx="2" />;
      })}
    </svg>
  );
}

export function HeroCard({ ref }: { ref: Ref<DemoHandle> }) {
  const card = useRef<HTMLDivElement>(null);
  const demo = useDemoCall(card);
  const { now } = demo;
  useImperativeHandle(ref, () => ({
    watch: () => {
      card.current?.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      demo.replay();
    },
  }));

  const ended = now.phase === 'ended';
  return (
    <div className="stage">
      <svg className="shapes" viewBox="0 0 720 640" aria-hidden>
        <defs>
          <linearGradient id="shape-a" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#8fd0ff" /><stop offset="0.45" stopColor="#7f9bff" /><stop offset="1" stopColor="#6a4df5" /></linearGradient>
          <linearGradient id="shape-b" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#a99bff" /><stop offset="1" stopColor="#6fa8ff" /></linearGradient>
          <linearGradient id="shape-c" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#dcd6ff" /><stop offset="1" stopColor="#cfe2ff" /></linearGradient>
        </defs>
        <path d="M100 320C96 500 230 622 410 618C560 614 668 540 676 430C684 340 590 330 480 360C330 400 104 180 100 320Z" fill="url(#shape-c)" opacity="0.7" />
        <path d="M92 214C84 98 168 28 286 34C398 40 470 96 512 190C560 300 508 470 380 496C230 526 102 372 92 214Z" fill="url(#shape-a)" />
        <path d="M640 448C672 500 650 566 584 580C508 596 430 560 440 508C452 448 596 376 640 448Z" fill="url(#shape-b)" />
      </svg>
      <Echo side="left" />
      <Echo side="right" />

      <div className="card-enter">
        <div className="card-turn">
          <div ref={card} role="group" aria-label="Demo call" className="call-card">
            <div className="flex items-center justify-between text-sm font-medium">
              <span className="flex items-center gap-2.5"><i className={cx('size-2.5 rounded-full', demo.playing ? 'bg-[#18b981]' : 'bg-[#a6adc0]')} />Demo call</span>
              <span className="tabular-nums">{now.clock}</span>
            </div>

            <div className={cx('rings', now.phase === 'ringing' && demo.running && 'rings-ringing')}><Symbol size={92} intro /></div>
            <p className="text-center text-xl font-bold leading-snug tracking-[-0.02em]">Maya</p>
            <p className="text-center text-ink-2">Front desk, Glow Hair Salon</p>

            <Waveform read={demo.level} active={demo.running} className="mt-4 h-11" />

            <div aria-hidden className="mt-3 h-[5.6rem] text-center">
              {now.phase === 'ringing' && <p className="pt-3 text-ink-2">{demo.playing ? 'Ringing' : 'Ready to play'}</p>}
              {now.phase === 'talking' && (
                <>
                  <p className="mb-0.5 flex h-6 items-center justify-center gap-1.5 text-sm font-semibold text-ink-2">
                    {lines[now.line].who === 'agent' ? <><img src={brand.logo.oneColour} width="16" height="16" alt="" />Maya</> : 'Caller'}
                  </p>
                  <p className="text-balance leading-[1.4]">{now.text}</p>
                </>
              )}
              {ended && <p className="px-2 pt-3"><b className="font-semibold">One booking saved.</b><br />Tuesday was dropped the moment Riya changed her mind.</p>}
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
      </div>

      <ol className="sr-only" aria-label="What is said in the demo call">
        {lines.map((l) => <li key={l.start}>{l.who === 'agent' ? 'Maya' : 'Caller'}: {l.text}{l.cutOff && ' (interrupted)'}</li>)}
      </ol>
    </div>
  );
}

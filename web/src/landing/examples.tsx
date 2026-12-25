import { AudioLines } from 'lucide-react';
import { useInView, type Variants } from 'motion/react';
import * as m from 'motion/react-m';
import { useRef, type ReactNode } from 'react';
import { Status } from '@/ui/kit';
import { useCalm } from '@/ui/motion';

/*
 * The four examples in "How it works". Each acts out its own step once, when most of it can be seen.
 * All the words and all the space are there from the start, so nothing jumps and screen readers miss nothing.
 * `custom` is the moment, in seconds, when a part has its turn.
 */
const ENTER = [0.16, 1, 0.3, 1] as const;
const STANDARD = [0.2, 0.7, 0.2, 1] as const;
const come: Variants = { before: { opacity: 0, x: -8 }, after: (at: number) => ({ opacity: 1, x: 0, transition: { delay: at, duration: 0.36, ease: ENTER } }) };
const land: Variants = { before: { opacity: 0, scale: 0.7 }, after: (at: number) => ({ opacity: 1, scale: 1, transition: { delay: at, duration: 0.42, ease: ENTER } }) };
const go: Variants = { before: { opacity: 1 }, after: (at: number) => ({ opacity: 0, transition: { delay: at, duration: 0.14 } }) };

function Scene({ className, children }: { className?: string; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  const seen = useInView(ref, { once: true, amount: 0.6 });
  const calm = useCalm();
  return <m.div ref={ref} initial={calm ? 'after' : 'before'} animate={calm || seen ? 'after' : 'before'} className={className}>{children}</m.div>;
}

const ROW = 'grid grid-cols-[6.5rem_minmax(0,1fr)_auto] items-center gap-3 py-3.5 max-sm:grid-cols-[4.75rem_minmax(0,1fr)]';
const Label = ({ children }: { children: ReactNode }) => <dt className="text-sm text-ink-3">{children}</dt>;
const END = 'max-sm:col-start-2';

// 1 ---------------------------------------------------------------------------------------------------

const BRIEF = [
  { said: 'We take haircut bookings.', label: 'Job', value: 'Take haircut bookings' },
  { said: 'We’re open ten to eight, but never on Mondays.', label: 'Fact', value: 'Open 10 am to 8 pm, closed on Mondays' },
  { said: 'And please, no discounts.', label: 'Limit', value: 'Never offer discounts' },
];
const SENTENCE = 0.85; // seconds for each one: it is said, then it is sorted
const sentence: Variants = { before: { opacity: 0.16 }, after: (at: number) => ({ opacity: 1, transition: { delay: at, duration: 0.45, ease: 'linear' } }) };

/** The owner talks, and each sentence turns into a line of the job. What was left out comes last. */
export const Brief = () => (
  <Scene>
    <p className="flex gap-3 border-b border-line pb-4 pt-2 text-ink-2">
      <AudioLines size={20} aria-hidden className="mt-0.5 shrink-0 text-primary" />
      <span>{BRIEF.map((b, i) => <m.span key={b.label} custom={0.1 + i * SENTENCE} variants={sentence}>{b.said} </m.span>)}</span>
    </p>
    <dl className="divide-y divide-line">
      {BRIEF.map((b, i) => <div key={b.label} className={ROW}><Label>{b.label}</Label><m.dd custom={0.55 + i * SENTENCE} variants={come} className="font-medium">{b.value}</m.dd></div>)}
      <div className={ROW}>
        <Label>Missing</Label>
        <m.dd custom={0.4 + BRIEF.length * SENTENCE} variants={come} className="font-medium">Your prices</m.dd>
        <m.dd custom={0.6 + BRIEF.length * SENTENCE} variants={land} className={END}><Status tone="warn">Needs an answer</Status></m.dd>
      </div>
    </dl>
  </Scene>
);

// 2 ---------------------------------------------------------------------------------------------------

const CALLERS = [
  { says: '“Tuesday. No, wait, Friday.”', result: 'Only Friday saved' },
  { says: '“Yes. Yes, that’s right.”', result: 'Booked once' },
  { says: '“Let me talk to someone.”', result: 'Put through' },
];
const CALL = 0.8;

/** One test call after another. Each result comes only after its caller has spoken. */
export const TestCalls = () => (
  <Scene>
    <dl className="divide-y divide-line">
      {CALLERS.map((c, i) => (
        <div key={c.says} className={ROW}>
          <Label>Caller {i + 1}</Label>
          <m.dd custom={0.1 + i * CALL} variants={come} className="font-medium">{c.says}</m.dd>
          <dd className={`grid justify-items-end max-sm:justify-items-start ${END}`}>
            <m.span aria-hidden data-passing custom={0.6 + i * CALL} variants={go} className="col-start-1 row-start-1"><Status tone="plain">Testing</Status></m.span>
            <m.span custom={0.7 + i * CALL} variants={land} className="col-start-1 row-start-1"><Status tone="good">{c.result}</Status></m.span>
          </dd>
        </div>
      ))}
    </dl>
  </Scene>
);

// 3 ---------------------------------------------------------------------------------------------------

const FACE = 'sheet col-start-1 row-start-1 px-5 py-3 [backface-visibility:hidden] sm:px-8 sm:py-5';
const turn: Variants = { before: { rotateY: 0 }, after: { rotateY: 180, transition: { delay: 0.7, duration: 0.9, ease: STANDARD } } };

/** The card turns once: the agent that passed on one side, and its number on the other. */
export const GoLive = () => (
  <Scene className="[perspective:1500px]">
    <m.div variants={turn} className="grid [transform-style:preserve-3d]">
      <div aria-hidden className={FACE}>
        <dl className="divide-y divide-line">
          <div className={ROW}><Label>Agent</Label><dd className="font-medium">Maya, version 2</dd><dd className={END}><Status tone="plain">Not live</Status></dd></div>
          <div className={ROW}><Label>Safety checks</Label><dd className="font-medium">All six passed</dd></div>
          <div className={ROW}><Label>Number</Label><dd className="font-medium">Not chosen yet</dd></div>
        </dl>
      </div>
      <div className={`${FACE} [transform:rotateY(180deg)]`}>
        <dl className="divide-y divide-line">
          <div className={ROW}><Label>Number</Label><dd className="font-medium">+1 415 555 0100</dd><m.dd custom={1.5} variants={land} className={END}><Status tone="good">Live</Status></m.dd></div>
          <div className={ROW}><Label>Answered by</Label><dd className="font-medium">Maya, version 2</dd></div>
          <div className={ROW}><Label>If no one’s free</Label><dd className="font-medium">Take a message</dd></div>
        </dl>
      </div>
    </m.div>
  </Scene>
);

// 4 ---------------------------------------------------------------------------------------------------

/** When each call arrives. A call takes the top line, and the ones before it move down by one. */
const ARRIVES = { priya: 1.7, riya: 0.9, unknown: 0.1 };
const MOVE = 0.42;
const pushed = (below: number): Variants => ({
  before: { opacity: 0, y: `${-100 * below}%` },
  after: (at: number) => {
    // From the top line down to its own, one line each time a newer call arrives.
    const moves = [ARRIVES.riya, ARRIVES.priya].filter((t) => t > at);
    const last = (moves.at(-1) ?? at) + MOVE;
    const y = [-100 * below], times = [0];
    moves.forEach((t, i) => { y.push(-100 * (below - i), -100 * (below - i - 1)); times.push(t / last, (t + MOVE) / last); });
    return { opacity: 1, y: y.map((v) => `${v}%`), transition: { opacity: { delay: at, duration: 0.36 }, y: { duration: last, times, ease: y.slice(1).map((_, i) => (i % 2 ? [...STANDARD] : 'linear')) } } };
  },
});
const first: Variants = { before: { opacity: 0, y: -10 }, after: (at: number) => ({ opacity: 1, y: 0, transition: { delay: at + 0.12, duration: 0.42, ease: ENTER } }) };
const CALLS = [
  { who: 'Priya', what: 'Wants a call about hair colour', tone: 'warn', end: 'Needs you', at: ARRIVES.priya, moves: first },
  { who: 'Riya', what: 'Booked a haircut for Friday, 11 am', tone: 'good', end: 'Done', at: ARRIVES.riya, moves: pushed(1) },
  { who: 'Unknown', what: 'Asked for prices', tone: 'good', end: 'Done', at: ARRIVES.unknown, moves: pushed(2) },
] as const;

/** Calls come in one by one, and the one that needs the owner goes to the top. Every line is equally tall, so they move by whole lines. */
export const Results = () => (
  <Scene>
    <dl className="grid auto-rows-fr divide-y divide-line">
      {CALLS.map((c) => <m.div key={c.who} custom={c.at} variants={c.moves} className={ROW}><Label>{c.who}</Label><dd className="font-medium">{c.what}</dd><dd className={END}><Status tone={c.tone}>{c.end}</Status></dd></m.div>)}
    </dl>
  </Scene>
);

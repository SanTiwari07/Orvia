/**
 * The scripted call on the landing page. Everything on screen is worked out from one number,
 * the seconds since it started, so pausing, replaying and skipping can never disagree.
 */
export type Speaker = 'agent' | 'caller';
export interface Line { who: Speaker; text: string; cutOff?: boolean; start: number; end: number }
export interface Booking { day: string; time?: string; state: 'checking' | 'cancelled' | 'confirming' | 'booked' }
export interface Moment { phase: 'ringing' | 'talking' | 'ended'; speaker: Speaker | null; line: number; text: string; booking: Booking | null }

export const RING = 1.6;
const WORDS_PER_SECOND = 3.1;
const PAUSE = 0.55;

const script: Pick<Line, 'who' | 'text' | 'cutOff'>[] = [
  { who: 'agent', text: 'Hi, this is Maya, the AI assistant at Glow Hair Salon. How can I help?' },
  { who: 'caller', text: 'Hi, could I get a haircut on Tuesday afternoon?' },
  { who: 'agent', text: 'Let me check. Tuesday’s got three o’clock, or half past', cutOff: true },
  { who: 'caller', text: 'Sorry, actually, not Tuesday. Is Friday morning free?' },
  { who: 'agent', text: 'It is. I’ve got half past ten, or eleven o’clock.' },
  { who: 'caller', text: 'Eleven, please. It’s Riya.' },
  { who: 'agent', text: 'So that’s a haircut on Friday at eleven, for Riya. Shall I book it?' },
  { who: 'caller', text: 'Yes, please.' },
  { who: 'agent', text: 'You’re booked, Riya. See you Friday.' },
];

export const lines: Line[] = [];
for (const l of script) {
  const before = lines.at(-1);
  // Cutting in means no pause: the caller starts the instant the agent stops.
  const start = before ? before.end + (before.cutOff ? 0 : PAUSE) : RING;
  lines.push({ ...l, start, end: start + Math.max(1, l.text.split(' ').length / WORDS_PER_SECOND) });
}
export const duration = lines.at(-1)!.end + 0.8;

const [, asksTuesday, , changesMind, , picksTime, , saysYes] = lines;
const bookings: [from: number, booking: Booking][] = [
  [asksTuesday.end, { day: 'Tuesday', state: 'checking' }],
  [changesMind.start + 1.1, { day: 'Tuesday', state: 'cancelled' }],
  [changesMind.end + 0.4, { day: 'Friday', state: 'checking' }],
  [picksTime.end, { day: 'Friday', time: '11 am', state: 'confirming' }],
  [saysYes.end + 0.3, { day: 'Friday', time: '11 am', state: 'booked' }],
];

export function demoAt(seconds: number): Moment {
  const t = Math.min(seconds, duration);
  const booking = bookings.findLast(([from]) => t >= from)?.[1] ?? null;
  if (t < RING) return { phase: 'ringing', speaker: null, line: -1, text: '', booking };
  if (t >= duration) return { phase: 'ended', speaker: null, line: lines.length - 1, text: '', booking };
  const line = lines.findLastIndex((l) => t >= l.start);
  const { who, text, start, end, cutOff } = lines[line];
  const words = text.split(' ');
  const said = Math.min(words.length, Math.floor(((t - start) / (end - start)) * words.length) + 1);
  return { phase: 'talking', speaker: t < end ? who : null, line, text: words.slice(0, said).join(' ') + (cutOff && t >= end ? '…' : ''), booking };
}

/** Height of one waveform bar, from 0 to 1. A stand-in for real audio, which arrives with voice calls. */
export function level(seconds: number, bar: number, bars: number): number {
  const { speaker, line } = demoAt(seconds);
  if (!speaker) return 0;
  const { start, end } = lines[line];
  const edges = Math.min(1, (seconds - start) / 0.18, (end - seconds) / 0.18);
  const middle = Math.sin((Math.PI * (bar + 0.5)) / bars) ** 0.8;
  const syllable = 0.78 + 0.22 * Math.sin(seconds * 9 + line);
  const ripple = Math.abs(Math.sin(bar * 1.7 + seconds * 6.1) * Math.cos(bar * 0.63 - seconds * 4.3));
  return Math.max(0, Math.min(1, edges * middle * syllable * (0.3 + 1.1 * ripple)));
}

export function clock(seconds: number): string {
  const s = Math.max(0, Math.floor(Math.min(seconds, duration) - RING + 1e-6));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

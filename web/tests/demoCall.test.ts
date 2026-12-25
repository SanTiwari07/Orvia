import { describe, expect, it } from 'vitest';
import { clock, demoAt, duration, level, lines, RING } from '../src/landing/demoCall';

const every = (step = 0.05) => Array.from({ length: Math.ceil(duration / step) + 1 }, (_, i) => i * step);
const heard = (t: number) => demoAt(t);

describe('the demo call', () => {
  it('rings before anyone speaks', () => {
    expect(heard(RING / 2)).toMatchObject({ phase: 'ringing', speaker: null, text: '' });
  });
  it('says it is an AI in the first sentence', () => {
    expect(lines[0].who).toBe('agent');
    expect(lines[0].text.split(/[.?!]/)[0]).toMatch(/\bAI\b/);
  });
  it('keeps every agent turn to two sentences and one question', () => {
    for (const l of lines.filter((x) => x.who === 'agent')) {
      expect(l.text.match(/[.?!]/g)?.length ?? 0, l.text).toBeLessThanOrEqual(2);
      expect(l.text.match(/\?/g)?.length ?? 0, l.text).toBeLessThanOrEqual(1);
    }
  });
  it('cuts the agent off when the caller changes their mind', () => {
    const cut = lines.findIndex((l) => l.cutOff);
    expect(lines[cut].who).toBe('agent');
    expect(lines[cut + 1]).toMatchObject({ who: 'caller', start: lines[cut].end });
  });
  it('drops Tuesday for good once the caller changes their mind', () => {
    const changed = lines.find((l) => /not Tuesday/.test(l.text))!;
    expect(heard(changed.start - 0.1).booking).toMatchObject({ day: 'Tuesday', state: 'checking' });
    const after = every().filter((t) => t > changed.end).map((t) => heard(t).booking);
    expect(after.filter((b) => b?.day === 'Tuesday' && b.state !== 'cancelled')).toEqual([]);
  });
  it('books only after the caller says yes', () => {
    const yes = lines.find((l) => l.who === 'caller' && /^yes/i.test(l.text))!;
    const first = every().find((t) => heard(t).booking?.state === 'booked')!;
    expect(first).toBeGreaterThan(yes.start);
    expect(heard(duration).booking).toMatchObject({ day: 'Friday', time: '11 am', state: 'booked' });
  });
  it('never claims a booking before it is saved', () => {
    for (const t of every()) {
      const s = heard(t);
      if (s.speaker === 'agent' && /booked/i.test(s.text)) expect(s.booking?.state).toBe('booked');
    }
  });
  it('shows words as they are spoken, never ahead of them', () => {
    const l = lines[0];
    expect(heard(l.start + 0.05).text.length).toBeLessThan(l.text.length);
    expect(heard(l.end - 0.01).text).toBe(l.text);
  });
  it('ends', () => {
    expect(heard(duration)).toMatchObject({ phase: 'ended', speaker: null });
    expect(heard(duration + 60)).toEqual(heard(duration));
  });
});

describe('the waveform', () => {
  it('is still when nobody is speaking', () => {
    expect(level(RING / 2, 5, 40)).toBe(0);
    expect(level(duration, 5, 40)).toBe(0);
  });
  it('moves, within bounds, while someone speaks', () => {
    const at = lines[0].start + 1;
    const bars = Array.from({ length: 40 }, (_, i) => level(at, i, 40));
    expect(Math.max(...bars)).toBeGreaterThan(0.3);
    expect(bars.every((b) => b >= 0 && b <= 1)).toBe(true);
    expect(level(at, 7, 40)).toBe(level(at, 7, 40));
  });
});

describe('the timer', () => {
  it('starts when the call is answered', () => {
    expect(clock(0)).toBe('00:00');
    expect(clock(RING)).toBe('00:00');
    expect(clock(RING + 9.4)).toBe('00:09');
  });
  it('stops when the call ends', () => {
    expect(clock(duration + 60)).toBe(clock(duration));
  });
});

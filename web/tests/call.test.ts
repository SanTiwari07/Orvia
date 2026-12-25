import { describe, expect, it } from 'vitest';
import { captions, opening, wordsPlayed, type Captions, type FromServer } from '@/call/captions';
import { MicrophoneSound, SpeakerSound } from '@/call/sound';

const hum = (hz: number, seconds: number, rate: number) => Float32Array.from({ length: Math.round(seconds * rate) }, (_, i) => 0.5 * Math.sin((2 * Math.PI * hz * i) / rate));
/** How strong one pitch is in a sound. */
const strength = (sound: ArrayLike<number>, hz: number, rate: number) => {
  let a = 0, b = 0;
  for (let i = 0; i < sound.length; i++) { a += sound[i]! * Math.cos((2 * Math.PI * hz * i) / rate); b += sound[i]! * Math.sin((2 * Math.PI * hz * i) / rate); }
  return (2 * Math.hypot(a, b)) / sound.length;
};
const inBlocks = (sound: Float32Array, each: (block: Float32Array) => void) => { for (let i = 0; i + 128 <= sound.length; i += 128) each(sound.subarray(i, i + 128)); };
const steady = (count: number, value = 8000) => new Int16Array(count).fill(value);
const play = (s: SpeakerSound, samples: number) => { const out = new Float32Array(samples); inBlocks(out, (b) => s.fill(b)); return out; };

describe('sound from the microphone', () => {
  for (const rate of [48000, 44100, 16000]) {
    it(`leaves a ${rate} Hz microphone as even pieces of 16 kHz sound at the right pitch`, () => {
      const mic = new MicrophoneSound(rate);
      const pieces: Int16Array[] = [];
      inBlocks(hum(440, 1, rate), (b) => pieces.push(...mic.add(b)));
      expect(new Set(pieces.map((p) => p.length))).toEqual(new Set([1280]));
      expect(pieces.length).toBe(12); // a second is twelve and a half
      const all = pieces.flatMap((p) => [...p]);
      expect(strength(all, 440, 16000) / 32767).toBeGreaterThan(0.47);
    });
  }

  it('removes pitches that are too high to carry, so they do not come back as noise', () => {
    const mic = new MicrophoneSound(48000);
    const all: number[] = [];
    inBlocks(hum(13000, 1, 48000), (b) => mic.add(b).forEach((p) => all.push(...p)));
    expect(strength(all, 3000, 16000) / 32767).toBeLessThan(0.02);
  });

  it('never wraps a loud sound round to the other side', () => {
    const mic = new MicrophoneSound(16000);
    const loud = new Float32Array(16000).fill(1.4);
    const all: number[] = [];
    inBlocks(loud, (b) => mic.add(b).forEach((p) => all.push(...p)));
    expect(Math.min(...all.slice(200))).toBeGreaterThan(32000);
  });
});

describe('sound of the agent', () => {
  it('plays at the right speed and says exactly how much was played', () => {
    const s = new SpeakerSound(48000);
    s.add(steady(24000)); // one second
    play(s, 24064); // half a second, in whole blocks
    expect(s.played).toBe(501);
    expect(s.finished).toBe(false);
  });

  it('is finished only when everything has come and everything was played', () => {
    const s = new SpeakerSound(48000);
    s.add(steady(2400)); // 100 ms
    play(s, 9600);
    expect(s.finished).toBe(false);
    s.end();
    play(s, 128);
    expect(s.finished).toBe(true);
    expect(s.played).toBe(100);
  });

  it('waits for a little sound before it starts, and counts no silence as played', () => {
    const s = new SpeakerSound(48000);
    s.add(steady(480)); // 20 ms
    expect(play(s, 1280).every((v) => v === 0)).toBe(true);
    expect(s.played).toBe(0);
    s.end(); // nothing more is coming, so it plays what there is
    play(s, 2560);
    expect(s.played).toBe(20);
  });

  it('goes quiet within a hundredth of a second when it is stopped, without a click', () => {
    const s = new SpeakerSound(48000);
    s.add(steady(24000));
    const before = play(s, 4864); // whole blocks
    expect(s.stop()).toBe(s.played);
    const after = play(s, 4800);
    const steps = [before.at(-1)!, ...after].map((v, i, a) => Math.abs(v - (a[i - 1] ?? v)));
    expect(Math.max(...steps)).toBeLessThan(0.01);
    expect(after.slice(480).every((v) => v === 0)).toBe(true);
  });

  it('starts the next reply from nothing', () => {
    const s = new SpeakerSound(48000);
    s.add(steady(24000));
    play(s, 4800);
    s.stop();
    s.start();
    expect(s.played).toBe(0);
    s.add(steady(2400, -8000));
    const next = play(s, 2560);
    expect(Math.max(...next.slice(480))).toBeLessThanOrEqual(0);
  });
});

describe('the words shown', () => {
  const after = (...messages: FromServer[]) => messages.reduce<Captions>(captions, opening);
  const say = (turn: number, text: string): FromServer[] => [{ type: 'speaking', turn }, { type: 'say', turn, text }];

  it('appear as they are heard, never before', () => {
    const c = after(...say(1, 'We open at ten.'), { type: 'say', turn: 1, text: 'We close at eight.' });
    expect(wordsPlayed(c, 0)).toBe('');
    const half = wordsPlayed({ ...c, whole: 2000 }, 1000);
    expect('We open at ten. We close at eight.'.startsWith(half)).toBe(true);
    expect(half.length).toBeGreaterThan(8);
    expect(half.length).toBeLessThan(24);
    expect(wordsPlayed({ ...c, whole: 2000 }, 2000)).toBe('We open at ten. We close at eight.');
  });

  it('match what the server counts as heard', () => {
    // the same sentence and times are in server/tests/test_speech.py
    const c = { ...opening, reply: 'We are open from ten until eight.', whole: 0 };
    expect(wordsPlayed(c, 1000)).toBe('We are open');
  });

  it('are replaced by what was really kept', () => {
    const c = after(...say(1, 'We open at ten. We close at eight.'), { type: 'stop', turn: 1 }, { type: 'lines', lines: [{ who: 'agent', text: 'We open' }] });
    expect(c.lines).toEqual([{ who: 'agent', text: 'We open' }]);
    expect(c.reply).toBe('');
  });

  it('of a caller are shown while they speak and cleared once they are kept', () => {
    const talking = after({ type: 'hearing', text: 'My code is ••••' });
    expect(talking.hearing).toBe('My code is ••••');
    expect(after({ type: 'hearing', text: 'My code is ••••' }, { type: 'lines', lines: [{ who: 'caller', text: 'My code is [removed]' }] }).hearing).toBe('');
  });

  it('of an old reply never join a new one', () => {
    const c = after(...say(1, 'One.'), ...say(2, 'Two.'), { type: 'say', turn: 1, text: 'Late.' }, { type: 'spoken', turn: 1, ms: 900 });
    expect(c.reply).toBe('Two.');
    expect(c.whole).toBe(0);
  });
});

// Speakers run at many rates. At 48,000 every step is exact. At others it is rounded, and after a real reply of some lengths the player
// once believed a sliver of sound was left when nothing was, and stopped working for the rest of the call.
it.each([16000, 22050, 32000, 44100, 48000, 88200, 96000])('replies of every length play to their very end on speakers at %i', (rate) => {
  for (let k = 0; k < 40; k++) {
    const total = 102240 - 480 * k; // the greeting is 102,240 samples long, in pieces of 2,400
    const s = new SpeakerSound(rate);
    s.start();
    for (let left = total; left > 0; left -= 2400) s.add(new Int16Array(Math.min(2400, left)).fill(9000));
    s.end();
    play(s, Math.ceil(((total / 24000 + 0.1) * rate) / 128) * 128);
    expect([total, s.finished, s.played]).toEqual([total, true, Math.floor(total / 24)]);
  }
});

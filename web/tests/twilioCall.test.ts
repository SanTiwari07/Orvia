import { EventEmitter } from 'node:events';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { TwilioCall, type Connect } from '@/call/twilioCall';

// Twilio's side of a call, with the events and methods its library documents.
class FakeLine extends EventEmitter {
  parameters = { CallSid: 'CA1' };
  muted: boolean[] = []; digits: string[] = []; hungUp = 0;
  mute(on: boolean) { this.muted.push(on); }
  sendDigits(d: string) { this.digits.push(d); }
  disconnect() { this.hungUp++; }
  getRemoteStream() { return undefined; }
  getLocalStream() { return undefined; }
}
class Quiet { frequencyBinCount = 8; currentTime = 0; state = 'running'; destination = {}; gain = { setTargetAtTime() {}, cancelScheduledValues() {} }; connect() { return this; } start() {} stop() {} resume = async () => {}; close = async () => { this.state = 'closed'; }; getByteFrequencyData() {} }

let line: FakeLine, destroyed: number, followed: object, given: Record<string, string>[], stopped: number, tokenStatus: number;
const connect: Connect = async (_token, params) => { given.push(params); return { device: { destroy: () => { destroyed++; } }, line: line as never }; };
const settle = () => vi.advanceTimersByTimeAsync(0);

beforeEach(() => {
  vi.useFakeTimers();
  [line, destroyed, given, stopped, tokenStatus] = [new FakeLine(), 0, [], 0, 200];
  followed = { over: false, result: null, lines: [{ who: 'agent', text: 'Hello.' }], reply: '', notice: '' };
  for (const name of ['AudioContext', 'AnalyserNode', 'GainNode', 'OscillatorNode']) vi.stubGlobal(name, Quiet);
  vi.stubGlobal('window', { isSecureContext: true, AudioWorkletNode: 1 });
  vi.stubGlobal('navigator', { mediaDevices: { getUserMedia: async () => ({ getTracks: () => [{ stop: () => { stopped++; } }] }) } });
  vi.stubGlobal('fetch', async (url: string) => (String(url).includes('token') ? new Response(JSON.stringify(tokenStatus === 200 ? { token: 't', pass: 'once' } : { error: 'Not set up yet.' }), { status: tokenStatus }) : new Response(JSON.stringify(followed))));
});
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });

const begin = async () => { const c = new TwilioCall({ path: '/preview', body: { agent: 1 } }, connect); await c.start(); return c; };
const talking = async () => { const c = await begin(); line.emit('accept'); await settle(); return c; };

describe('a call through Twilio', () => {
  it('rings until Twilio connects it, and hands over the pass', async () => {
    const c = await begin();
    expect([c.state.phase, given, stopped]).toEqual(['ringing', [{ pass: 'once' }], 1]);
    line.emit('accept');
    await settle();
    expect(c.state.phase).toBe('talking');
    expect(c.state.words.lines).toEqual([{ who: 'agent', text: 'Hello.' }]);
  });

  it('shows who is speaking from the sound, not from a guess', async () => {
    const c = await talking();
    line.emit('volume', 0, 0.3);
    expect(c.state.speaking).toBe(true);
    await vi.advanceTimersByTimeAsync(700);
    line.emit('volume', 0.2, 0);
    expect(c.state.speaking).toBe(false);
  });

  it('keeps a mute pressed while it rang', async () => {
    const c = await begin();
    c.mute(true);
    line.emit('accept');
    expect(line.muted.at(-1)).toBe(true);
    c.press('5');
    expect(line.digits).toEqual(['5']);
  });

  it('comes back after a lost connection', async () => {
    const c = await talking();
    line.emit('reconnecting');
    expect(c.state.phase).toBe('lost');
    line.emit('reconnected');
    expect(c.state.phase).toBe('talking');
  });

  it('ends once, frees the microphone, and shows the result when the server has it', async () => {
    const c = await talking();
    followed = { over: true, result: 'Booked a haircut', lines: [], reply: '', notice: '' };
    c.end();
    line.emit('disconnect');
    await settle();
    expect([c.state.phase, c.state.ended?.text, c.state.ended?.result]).toEqual(['ended', 'You ended the call.', 'Booked a haircut']);
    expect([line.hungUp, destroyed]).toEqual([1, 1]);
    expect(c.state.words.lines).toHaveLength(1); // what was said stays to read
  });

  it('hangs up when the screen closes while it is still connecting', async () => {
    let connected = () => {};
    const slow: Connect = (t, p) => new Promise((ok) => { connected = () => void connect(t, p).then(ok); });
    const c = new TwilioCall({ path: '/preview', body: { agent: 1 } }, slow);
    const started = c.start();
    await settle(); await settle();
    c.close();
    connected();
    await started;
    expect([line.hungUp, destroyed]).toEqual([1, 1]);
  });

  it('says why when it cannot connect', async () => {
    const c = new TwilioCall({ path: '/preview', body: { agent: 1 } }, async () => { throw new Error('31005'); });
    await c.start();
    expect(c.state.ended?.text).toBe('The call couldn’t connect. Try again in a minute.');
    expect(c.state.ended?.text).not.toContain('31005');
  });
});

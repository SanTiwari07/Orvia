import type { Call as PhoneLine, Device } from '@twilio/voice-sdk';
import { api, type ApiError } from '@/api';
import { loudness, ringing, START, supported, troubleWith, type CallState, type Line, type Talk } from './call';

const ASK_EVERY = 700;
const QUIET_AFTER = 600; // pauses between words are shorter than this
const AUDIBLE = 0.01;

interface Followed { over: boolean; result: string | null; lines: CallState['words']['lines']; reply: string; notice: string }
export type Connect = (token: string, params: Record<string, string>) => Promise<{ device: Pick<Device, 'destroy'>; line: PhoneLine }>;

/** Twilio's own library, loaded only when a call starts. */
const connect: Connect = async (token, params) => {
  const { Device } = await import('@twilio/voice-sdk');
  const device = new Device(token, { logLevel: 'error', closeProtection: false });
  device.on('error', () => {}); // the call reports it too, and an event nobody listens for would be thrown
  device.audio?.outgoing(false); // we ring ourselves
  try {
    return { device, line: await device.connect({ params }) };
  } catch (e) {
    device.destroy();
    throw e;
  }
};

/** One call from this browser through Twilio, to the same agent that answers the phone. The words come from our server, because the sound goes straight to Twilio. */
export class TwilioCall implements Talk {
  state = START;
  private readonly watchers = new Set<() => void>();
  private ctx?: AudioContext;
  private ring?: () => void;
  private device?: Pick<Device, 'destroy'>;
  private phone?: PhoneLine;
  private hearing?: Parameters<typeof loudness>[0];
  private follower?: ReturnType<typeof setTimeout>;
  private lastSound = -Infinity;
  private closed = false;

  constructor(private readonly line: Line, private readonly connect_: Connect = connect) {}

  watch = (f: () => void) => { this.watchers.add(f); return () => { this.watchers.delete(f); }; };
  read = () => this.state;
  private set(change: Partial<CallState>) { this.state = { ...this.state, ...change }; this.watchers.forEach((f) => f()); }

  /** Must begin with a click, or the browser will not play sound. */
  async start() {
    this.set({ ...START, phase: 'asking' });
    if (!supported()) return this.set({ phase: 'before', trouble: 'unsupported' });
    try {
      this.ctx = new AudioContext({ latencyHint: 'interactive' });
      const resumed = this.ctx.resume();
      // Asked here first, so a refusal can be explained. Twilio's library then opens the microphone itself.
      (await navigator.mediaDevices.getUserMedia({ audio: true })).getTracks().forEach((t) => t.stop());
      await resumed;
    } catch (e) {
      this.quiet();
      return this.set({ phase: 'before', trouble: troubleWith(e) });
    }
    if (this.closed) return this.quiet();
    this.set({ phase: 'ringing' });
    this.ring = ringing(this.ctx);
    try {
      const given = await api<{ token: string; pass: string }>('owner', '/calls/token', { method: 'POST', body: { agent: this.line.body?.agent } });
      if (this.over()) return;
      const { device, line } = await this.connect_(given.token, { pass: given.pass });
      if (this.over()) { line.disconnect(); return device.destroy(); } // they hung up while it rang
      [this.device, this.phone] = [device, line];
      this.listen(line);
    } catch (e) {
      if (!this.over()) this.finish('fault', (e as ApiError).status ? (e as ApiError).message : 'The call couldn’t connect. Try again in a minute.', null);
    }
  }

  private over = () => this.closed || this.state.phase === 'ended';

  private listen(line: PhoneLine) {
    line.on('accept', () => {
      this.ring?.();
      this.connectSound(line);
      if (this.state.muted) line.mute(true);
      this.set({ phase: 'talking', startedAt: performance.now() });
      void this.follow();
    });
    line.on('volume', (_mine: number, theirs: number) => {
      const now = performance.now();
      if (theirs > AUDIBLE) this.lastSound = now;
      const speaking = this.state.phase === 'talking' && now - this.lastSound < QUIET_AFTER;
      if (speaking !== this.state.speaking) this.set({ speaking });
    });
    line.on('reconnecting', () => { if (!this.over()) this.set({ phase: 'lost', speaking: false }); });
    line.on('reconnected', () => { if (!this.over()) this.set({ phase: 'talking' }); });
    line.on('error', () => { if (this.state.phase === 'ringing') this.finish('fault', 'The call couldn’t connect. Try again in a minute.', null); });
    for (const event of ['disconnect', 'cancel', 'reject'] as const) line.on(event, () => void this.hungUp());
  }

  private connectSound(line: PhoneLine) {
    const ctx = this.ctx!;
    const analyser = (stream?: MediaStream) => {
      const a = new AnalyserNode(ctx, { fftSize: 1024, smoothingTimeConstant: 0.78, minDecibels: -82, maxDecibels: -22 });
      if (stream) ctx.createMediaStreamSource(stream).connect(a);
      return a;
    };
    const [voice, mic] = [analyser(line.getRemoteStream()), analyser(line.getLocalStream())];
    this.hearing = { voice, mic, bins: new Uint8Array(voice.frequencyBinCount) };
  }

  // The words --------------------------------------------------------------------------------------

  private ask = () => api<Followed>('owner', `/calls/live/${this.phone?.parameters.CallSid}`);

  private async follow() {
    try {
      const f = await this.ask();
      if (this.over()) return;
      if (!f.over) this.set({ words: { ...this.state.words, lines: f.lines, reply: f.reply }, heard: f.reply, notice: f.notice });
    } catch { /* the captions miss a beat, and the call goes on */ }
    if (!this.over()) this.follower = setTimeout(() => void this.follow(), ASK_EVERY);
  }

  private async hungUp(why = 'agent', text = 'The call has ended.') {
    if (this.over()) return;
    const id = this.phone?.parameters.CallSid;
    this.finish(why, text, null);
    if (!id) return;
    const { ended } = this.state;
    // The server writes the result once Twilio tells it the call is over.
    for (let tries = 0; tries < 6 && this.state.ended === ended && !this.closed; tries++) {
      const f = await api<Followed>('owner', `/calls/live/${id}`).catch(() => null);
      if (f?.over && f.result && this.state.ended === ended) return this.set({ ended: { ...ended!, result: f.result } });
      await new Promise((ok) => setTimeout(ok, ASK_EVERY));
    }
  }

  // What the caller can do -------------------------------------------------------------------------

  mute(on: boolean) { this.phone?.mute(on); this.set({ muted: on }); }
  press(digit: string) { this.phone?.sendDigits(digit); }
  end() { void this.hungUp('you', 'You ended the call.'); }
  close() { this.closed = true; this.quiet(); }

  private finish(why: string, text: string, result: string | null) {
    const { startedAt, words } = this.state;
    this.set({ phase: 'ended', speaking: false, words: { ...words, reply: '' }, ended: { why, text, result, seconds: startedAt ? Math.round((performance.now() - startedAt) / 1000) : 0 } });
    this.quiet();
  }

  private quiet() {
    clearTimeout(this.follower);
    this.ring?.();
    this.phone?.disconnect();
    this.device?.destroy();
    if (this.ctx && this.ctx.state !== 'closed') void this.ctx.close();
    this.ctx = this.phone = this.device = this.hearing = undefined;
  }

  level = (bar: number, bars: number) => loudness(this.hearing, this.state, bar, bars);
}

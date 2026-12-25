import { api, type ApiError } from '@/api';
import { captions, opening, wordsPlayed, type Captions, type FromServer } from './captions';
import { VOICE_RATE } from './sound';
import type { FromSpeaker, ToSpeaker } from './sound.worklet';
import workletFile from './sound.worklet.ts?worker&url';

/** What is wrong with the microphone, if anything. */
export type Trouble = 'refused' | 'missing' | 'busy' | 'unsupported';
export type Phase = 'before' | 'asking' | 'ringing' | 'talking' | 'lost' | 'ended';
export interface CallState {
  phase: Phase;
  trouble: Trouble | null;
  words: Captions;
  heard: string; // of the reply being spoken now
  speaking: boolean; // the agent
  muted: boolean;
  startedAt: number; // on the page's own clock
  notice: string;
  ended: { why: string; text: string; result: string | null; seconds: number } | null;
}
/** Where to ask for a call, and with which agent. */
export interface Line { path: '/preview' | '/demo'; body?: { agent: number } }
export const START: CallState = { phase: 'before', trouble: null, words: opening, heard: '', speaking: false, muted: false, startedAt: 0, notice: '', ended: null };

const BACK_WITHIN = 14_000; // the server keeps a lost call for 15 seconds
const TRY_EVERY = 1_500;
const KEYS = '123456789*0#';
const TONES = [[697, 770, 852, 941], [1209, 1336, 1477]] as const; // what a phone key sounds like
const wait = (ms: number) => new Promise((ok) => setTimeout(ok, ms));

export const supported = () => window.isSecureContext && !!navigator.mediaDevices?.getUserMedia && 'AudioWorkletNode' in window;

export function troubleWith(e: unknown): Trouble {
  const name = e instanceof DOMException ? e.name : '';
  return name === 'NotAllowedError' ? 'refused' : name === 'NotFoundError' || name === 'OverconstrainedError' ? 'missing' : name === 'NotReadableError' || name === 'AbortError' ? 'busy' : 'unsupported';
}

/** What the call screen needs from a call, whichever way the sound travels. */
export interface Talk {
  watch: (f: () => void) => () => void;
  read: () => CallState;
  start: () => Promise<void>;
  mute: (on: boolean) => void;
  press: (digit: string) => void;
  end: () => void;
  close: () => void;
  level: (bar: number, bars: number) => number;
}

interface Hearing { voice: AnalyserNode; mic: AnalyserNode; bins: Uint8Array<ArrayBuffer> }
/** The height of one bar, from the real sound: the agent's while it speaks, otherwise the caller's. */
export function loudness(hearing: Hearing | undefined, { phase, speaking, muted }: CallState, bar: number, bars: number) {
  if (!hearing || phase !== 'talking' || (!speaking && muted)) return 0;
  if (bar === 0) hearing[speaking ? 'voice' : 'mic'].getByteFrequencyData(hearing.bins);
  const out = Math.abs(bar - (bars - 1) / 2) / ((bars - 1) / 2);
  const loud = hearing.bins[2 + Math.round(out ** 1.3 * 40)]! / 255;
  return loud ** 1.3 * (1 - 0.4 * out) * (matchMedia('(prefers-reduced-motion: reduce)').matches ? 0.5 : 1);
}

/** One call from this browser: microphone, connection, speaker and words. It keeps no sound. */
export class Call implements Talk {
  state = START;
  private readonly watchers = new Set<() => void>();
  private ctx?: AudioContext;
  private stream?: MediaStream;
  private speaker?: AudioWorkletNode;
  private hearing?: Hearing;
  private ring?: () => void;
  private ws?: WebSocket;
  private id = '';
  private closed = false;
  private told = 0; // when the server last heard how much was played

  constructor(private readonly line: Line) {}

  watch = (f: () => void) => { this.watchers.add(f); return () => { this.watchers.delete(f); }; };
  read = () => this.state;
  private set(change: Partial<CallState>) { this.state = { ...this.state, ...change }; this.watchers.forEach((f) => f()); }

  // Starting ---------------------------------------------------------------------------------------

  /** Must begin with a click, or the browser will not play sound. */
  async start() {
    this.set({ ...START, phase: 'asking' });
    if (!supported()) return this.set({ phase: 'before', trouble: 'unsupported' });
    try {
      this.ctx = new AudioContext({ latencyHint: 'interactive' });
      const resumed = this.ctx.resume();
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
      await Promise.all([resumed, this.ctx.audioWorklet.addModule(workletFile)]);
    } catch (e) {
      this.quiet();
      return this.set({ phase: 'before', trouble: troubleWith(e) });
    }
    if (this.closed) return this.quiet();
    this.connectSound(this.ctx, this.stream);
    this.set({ phase: 'ringing' });
    this.ring = ringing(this.ctx);
    try {
      this.open(await this.pass());
    } catch (e) {
      this.finish('closed', (e as ApiError).message, null);
    }
  }

  private pass = async () => (await api<{ pass: string }>('owner', this.line.path, { method: 'POST', body: { ...this.line.body, ...(this.id && { call: this.id }) } })).pass;

  private connectSound(ctx: AudioContext, stream: MediaStream) {
    const analyser = () => new AnalyserNode(ctx, { fftSize: 1024, smoothingTimeConstant: 0.78, minDecibels: -82, maxDecibels: -22 });
    const [voice, mic] = [analyser(), analyser()];
    this.hearing = { voice, mic, bins: new Uint8Array(voice.frequencyBinCount) };
    const source = ctx.createMediaStreamSource(stream);
    const microphone = new AudioWorkletNode(ctx, 'microphone', { numberOfOutputs: 0, channelCount: 1, channelCountMode: 'explicit' });
    source.connect(mic);
    source.connect(microphone);
    microphone.port.onmessage = ({ data }: MessageEvent<ArrayBuffer>) => { if (this.state.phase === 'talking' && this.ws?.readyState === WebSocket.OPEN) this.ws.send(this.state.muted ? new ArrayBuffer(data.byteLength) : data); }; // nothing said just before Mute slips out after it
    stream.getAudioTracks()[0]!.addEventListener('ended', () => this.set({ notice: 'Your microphone was disconnected. Reconnect it, then call again.' }));

    this.speaker = new AudioWorkletNode(ctx, 'speaker', { numberOfInputs: 0, outputChannelCount: [1] });
    this.speaker.connect(new BiquadFilterNode(ctx, { type: 'lowpass', frequency: Math.min(VOICE_RATE, ctx.sampleRate) * 0.46 })).connect(voice).connect(ctx.destination);
    this.speaker.port.onmessage = ({ data }: MessageEvent<FromSpeaker>) => this.fromSpeaker(data);
    // A sound part that fails stays silent for good, so say so instead of leaving the caller to wonder.
    microphone.onprocessorerror = this.speaker.onprocessorerror = () => { if (this.state.phase !== 'ended') this.finish('fault', 'The sound stopped working.', null); };
  }

  // The connection ---------------------------------------------------------------------------------

  private open(pass: string) {
    if (this.closed) return;
    const ws = new WebSocket(`${location.origin.replace(/^http/, 'ws')}/api/live`);
    ws.binaryType = 'arraybuffer';
    this.ws = ws;
    ws.onopen = () => ws.send(JSON.stringify({ type: 'start', pass }));
    ws.onmessage = ({ data }) => { if (ws === this.ws) { if (typeof data === 'string') this.heardFromServer(JSON.parse(data) as FromServer); else this.toSpeaker(data as ArrayBuffer); } };
    ws.onclose = () => { if (ws === this.ws && this.state.phase !== 'ended') void this.lost(); };
  }

  private send(message: object) { if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(message)); }
  private toSpeaker(message: ToSpeaker) { this.speaker?.port.postMessage(message, message instanceof ArrayBuffer ? [message] : []); }

  private heardFromServer(m: FromServer) {
    const words = captions(this.state.words, m);
    switch (m.type) {
      case 'ready':
        this.id = m.call;
        this.ring?.();
        this.set({ phase: 'talking', startedAt: performance.now() - m.used * 1000, notice: '' });
        if (this.state.muted) this.send({ type: 'mute', on: true });
        break;
      case 'speaking': this.toSpeaker('start'); this.set({ words, speaking: true, heard: '' }); break;
      case 'spoken': this.toSpeaker('end'); this.set({ words }); break;
      case 'stop': this.toSpeaker('stop'); this.set({ speaking: false }); break;
      case 'lines': this.set({ words, heard: '' }); break;
      case 'notice': this.set({ notice: m.text }); break;
      case 'ended': this.finish(m.why, m.text, m.result); break;
      default: this.set({ words });
    }
  }

  private fromSpeaker(m: FromSpeaker) {
    const late = ((this.ctx?.outputLatency || this.ctx?.baseLatency) ?? 0) * 1000; // played, but still on its way to the ear
    const { turn } = this.state.words;
    if ('stopped' in m) this.send({ type: 'stopped', turn, ms: Math.max(0, Math.round(m.stopped - late)) });
    else if ('finished' in m) setTimeout(() => { if (turn === this.state.words.turn && this.state.speaking) { this.set({ speaking: false, heard: this.state.words.reply }); this.send({ type: 'finished', turn }); } }, late);
    else {
      const ms = Math.max(0, Math.round(m.played - late));
      this.set({ heard: wordsPlayed(this.state.words, ms) });
      if (performance.now() - this.told > 180) { this.told = performance.now(); this.send({ type: 'played', ms }); }
    }
  }

  /** The connection dropped. The call waits a short time on the server, so go back to it. */
  private async lost() {
    this.toSpeaker('stop');
    if (!this.id) return this.finish('fault', 'The call couldn’t connect. Try again in a minute.', null);
    this.set({ phase: 'lost', speaking: false });
    for (const until = performance.now() + BACK_WITHIN; performance.now() < until && this.state.phase === 'lost'; await wait(TRY_EVERY)) {
      try {
        const pass = await this.pass();
        if (this.state.phase === 'lost') this.open(pass);
        return;
      } catch (e) {
        if ((e as ApiError).status) break; // the server answered: that call is over
      }
    }
    if (this.state.phase === 'lost') this.finish('lost', 'The connection was lost.', null);
  }

  // What the caller can do -------------------------------------------------------------------------

  mute(on: boolean) {
    this.stream?.getAudioTracks().forEach((t) => { t.enabled = !on; });
    this.set({ muted: on });
    this.send({ type: 'mute', on });
  }

  press(digit: string) {
    if (this.ctx) keyTone(this.ctx, digit);
    this.send({ type: 'press', digit });
  }

  end() {
    this.toSpeaker('stop');
    if (this.state.phase === 'talking') { this.send({ type: 'end' }); this.set({ speaking: false }); setTimeout(() => { if (this.state.phase !== 'ended') this.finish('you', 'You ended the call.', null); }, 1500); } else this.finish('you', 'You ended the call.', null);
  }

  /** The screen is closing. */
  close() { this.closed = true; this.quiet(); }

  private finish(why: string, text: string, result: string | null) {
    const { startedAt } = this.state;
    this.set({ phase: 'ended', speaking: false, ended: { why, text, result, seconds: startedAt ? Math.round((performance.now() - startedAt) / 1000) : 0 } });
    this.quiet();
  }

  private quiet() {
    this.ring?.();
    this.stream?.getTracks().forEach((t) => t.stop()); // the browser's microphone light goes out
    if (this.ws && this.ws.readyState < WebSocket.CLOSING) { this.send({ type: 'end' }); this.ws.close(1000); }
    if (this.ctx && this.ctx.state !== 'closed') void this.ctx.close();
    this.ctx = this.stream = this.speaker = this.hearing = this.ws = undefined;
    this.id = '';
  }

  level = (bar: number, bars: number) => loudness(this.hearing, this.state, bar, bars);
}

/** A quiet ring until the returned function is called. */
export function ringing(ctx: AudioContext) {
  const loud = new GainNode(ctx, { gain: 0 });
  loud.connect(ctx.destination);
  const tones = [400, 450].map((frequency) => { const o = new OscillatorNode(ctx, { frequency }); o.connect(loud); o.start(); return o; });
  const ring = () => { for (const from of [0.05, 0.65]) { const t = ctx.currentTime + from; loud.gain.setTargetAtTime(0.035, t, 0.02); loud.gain.setTargetAtTime(0, t + 0.4, 0.03); } };
  ring();
  const again = setInterval(ring, 3000);
  let over = false;
  return () => {
    if (over) return;
    over = true;
    clearInterval(again);
    if (ctx.state === 'closed') return;
    loud.gain.cancelScheduledValues(ctx.currentTime);
    loud.gain.setTargetAtTime(0, ctx.currentTime, 0.02);
    tones.forEach((o) => o.stop(ctx.currentTime + 0.2));
  };
}

function keyTone(ctx: AudioContext, digit: string) {
  const at = KEYS.indexOf(digit);
  const loud = new GainNode(ctx, { gain: 0.05 });
  loud.connect(ctx.destination);
  loud.gain.setTargetAtTime(0, ctx.currentTime + 0.12, 0.015);
  for (const frequency of [TONES[0][Math.floor(at / 3)]!, TONES[1][at % 3]!]) { const o = new OscillatorNode(ctx, { frequency }); o.connect(loud); o.start(); o.stop(ctx.currentTime + 0.2); }
}

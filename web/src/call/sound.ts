// The arithmetic of call sound. It runs on the browser's sound thread and has no other parts, so it can be tested anywhere.

export const HEAR_RATE = 16000; // what the server listens to
export const VOICE_RATE = 24000; // what the agent's voice arrives as
const PIECE = HEAR_RATE * 0.08;
const HEAD_START = VOICE_RATE * 0.06; // sound to have ready before playing, so a slow moment is not heard
const FADE = 0.005;

/** Lets low sounds through. Two of them in a row take away what 16 kHz sound cannot carry. */
class LowPass {
  private x1 = 0; private x2 = 0; private y1 = 0; private y2 = 0;
  private readonly b0: number; private readonly b1: number; private readonly a1: number; private readonly a2: number;
  constructor(cutoff: number, rate: number, q: number) {
    const w = (2 * Math.PI * cutoff) / rate;
    const alpha = Math.sin(w) / (2 * q);
    const a0 = 1 + alpha;
    this.b1 = (1 - Math.cos(w)) / a0;
    this.b0 = this.b1 / 2;
    this.a1 = (-2 * Math.cos(w)) / a0;
    this.a2 = (1 - alpha) / a0;
  }
  next(x: number) {
    const y = this.b0 * (x + this.x2) + this.b1 * this.x1 - this.a1 * this.y1 - this.a2 * this.y2;
    this.x2 = this.x1; this.x1 = x; this.y2 = this.y1; this.y1 = y;
    return y;
  }
}

/** Turns whatever the microphone gives into even pieces of 16 kHz sound. */
export class MicrophoneSound {
  private readonly step: number;
  private readonly filters: LowPass[];
  private at = 0;
  private last = 0;
  private piece = new Int16Array(PIECE);
  private filled = 0;
  constructor(rate: number) {
    this.step = rate / HEAR_RATE;
    this.filters = rate > HEAR_RATE ? [0.51, 0.6, 0.9, 2.56].map((q) => new LowPass(6800, rate, q)) : [];
  }
  add(block: Float32Array): Int16Array<ArrayBuffer>[] {
    const done: Int16Array<ArrayBuffer>[] = [];
    for (const raw of block) {
      const now = this.filters.reduce((x, f) => f.next(x), raw);
      for (; this.at <= 1; this.at += this.step) {
        const value = this.last + (now - this.last) * this.at;
        this.piece[this.filled++] = Math.round(Math.max(-1, Math.min(1, value)) * 32767);
        if (this.filled === PIECE) { done.push(this.piece); this.piece = new Int16Array(PIECE); this.filled = 0; }
      }
      this.at -= 1;
      this.last = now;
    }
    return done;
  }
}

/** Plays one reply at a time and knows exactly how much of it was played. */
export class SpeakerSound {
  private readonly step: number;
  private readonly fade: number;
  private queue: Int16Array[] = [];
  private held = 0; // samples in the queue. Whole numbers only, so rounding can never leave a sliver behind
  private at = 0; // in the first piece
  private done = 0; // samples in the pieces already played
  private running = false;
  private ended = false;
  private value = 0;
  private falling = 0;
  constructor(rate: number) { this.step = VOICE_RATE / rate; this.fade = 1 / (FADE * rate); }

  /** Milliseconds of this reply that were played. */
  get played() { return Math.floor(((this.done + this.at) * 1000) / VOICE_RATE); }
  get finished() { return this.ended && !this.queue.length; }
  get playing() { return this.running; }

  start() { this.queue = []; this.held = this.at = this.done = 0; this.running = this.ended = false; }
  add(sound: Int16Array) { if (sound.length) { this.queue.push(sound); this.held += sound.length; } }
  end() { this.ended = true; }
  stop() { const { played } = this; this.queue = []; this.held = 0; this.running = this.ended = false; this.falling = 1; return played; }

  fill(out: Float32Array) {
    for (let i = 0; i < out.length; i++) {
      if (!this.running && this.queue.length && (this.ended || this.held - this.at >= HEAD_START)) this.running = true;
      const piece = this.queue[0];
      if (this.running && piece) {
        const here = Math.floor(this.at);
        const next = here + 1 < piece.length ? piece[here + 1]! : this.queue[1]?.[0] ?? piece[here]!;
        this.value = (piece[here]! + (next - piece[here]!) * (this.at - here)) / 32768;
        this.falling = 1;
        out[i] = this.value;
        this.at += this.step;
        while (this.queue.length && this.at >= this.queue[0]!.length) { const { length } = this.queue.shift()!; this.at -= length; this.held -= length; this.done += length; }
        if (!this.queue.length) this.at = 0;
      } else {
        this.running = false;
        this.falling = Math.max(0, this.falling - this.fade);
        out[i] = this.value * this.falling;
      }
    }
  }
}

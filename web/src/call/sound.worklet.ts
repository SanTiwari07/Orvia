// Runs on the browser's sound thread, so a busy page never makes a call stutter.
import { MicrophoneSound, SpeakerSound } from './sound';

declare const sampleRate: number;
declare const registerProcessor: (name: string, made: new () => AudioWorkletProcessor) => void;
declare class AudioWorkletProcessor { readonly port: MessagePort }

class Microphone extends AudioWorkletProcessor {
  private readonly sound = new MicrophoneSound(sampleRate);
  process([input]: Float32Array[][]) {
    const block = input?.[0];
    if (block) for (const piece of this.sound.add(block)) this.port.postMessage(piece.buffer, [piece.buffer]);
    return true;
  }
}

export type ToSpeaker = 'start' | 'end' | 'stop' | ArrayBuffer;
export type FromSpeaker = { played: number } | { stopped: number } | { finished: number };

class Speaker extends AudioWorkletProcessor {
  private readonly sound = new SpeakerSound(sampleRate);
  private since = 0;
  private told = true;
  constructor() {
    super();
    this.port.onmessage = ({ data }: MessageEvent<ToSpeaker>) => {
      if (data === 'start') { this.sound.start(); this.told = false; } else if (data === 'end') this.sound.end();
      else if (data === 'stop') { this.told = true; this.say({ stopped: this.sound.stop() }); } else this.sound.add(new Int16Array(data));
    };
  }
  private say(message: FromSpeaker) { this.port.postMessage(message); }
  process(_: Float32Array[][], [output]: Float32Array[][]) {
    this.sound.fill(output![0]!);
    if (this.sound.finished && !this.told) { this.told = true; this.say({ finished: this.sound.played }); } else if (this.sound.playing && (this.since += 128) >= sampleRate / 10) { this.since = 0; this.say({ played: this.sound.played }); }
    return true;
  }
}

registerProcessor('microphone', Microphone);
registerProcessor('speaker', Speaker);

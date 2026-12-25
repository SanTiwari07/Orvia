import { api, ApiError } from '@/api';
import workletFile from '@/call/sound.worklet.ts?worker&url';

type FromServer = { type: 'ready' } | { type: 'said' | 'hearing' | 'ended'; text: string };

/** Speaking the job description. The words come back as text, which the owner can correct before anything is saved. */
export class Dictation {
  private ctx?: AudioContext;
  private stream?: MediaStream;
  private ws?: WebSocket;
  private over = false;

  constructor(private readonly agent: number, private readonly tell: (what: { listening?: boolean; said?: string; hearing?: string; ended?: string }) => void) {}

  /** Must begin with a click, or the browser will not listen. */
  async start(): Promise<void> {
    try {
      this.ctx = new AudioContext();
      const resumed = this.ctx.resume();
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
      await Promise.all([resumed, this.ctx.audioWorklet.addModule(workletFile)]);
      const { pass } = await api<{ pass: string }>('owner', '/dictation', { method: 'POST', body: { agent: this.agent } });
      if (this.over) return this.close();
      this.connect(this.ctx, this.stream, pass);
    } catch (e) {
      this.close();
      const refused = e instanceof DOMException && e.name === 'NotAllowedError';
      throw e instanceof ApiError ? e : new ApiError(refused ? 'Your browser blocked the microphone. Allow it with the icon at the left end of the address bar, or type the job instead.' : 'No microphone could be used. Check that one is connected, or type the job instead.', 0);
    }
  }

  private connect(ctx: AudioContext, stream: MediaStream, pass: string) {
    const ws = new WebSocket(`${location.origin.replace(/^http/, 'ws')}/api/dictate`);
    this.ws = ws;
    const microphone = new AudioWorkletNode(ctx, 'microphone', { numberOfOutputs: 0, channelCount: 1, channelCountMode: 'explicit' });
    let ready = false;
    microphone.port.onmessage = ({ data }: MessageEvent<ArrayBuffer>) => { if (ready && ws.readyState === WebSocket.OPEN) ws.send(data); };
    ws.onopen = () => ws.send(JSON.stringify({ type: 'start', pass }));
    ws.onmessage = ({ data }) => {
      const m = JSON.parse(data as string) as FromServer;
      if (m.type === 'ready') { ready = true; ctx.createMediaStreamSource(stream).connect(microphone); this.tell({ listening: true }); }
      else if (m.type === 'said') this.tell({ said: m.text, hearing: '' });
      else if (m.type === 'hearing') this.tell({ hearing: m.text });
      else { this.tell({ ended: m.text, listening: false, hearing: '' }); this.close(); }
    };
    ws.onclose = () => { if (!this.over) { this.tell({ ended: 'The connection was lost. What you said so far is in the box.', listening: false, hearing: '' }); this.close(); } };
  }

  /** Turns the microphone off, and lets the last words arrive. */
  finish(): void {
    this.stream?.getTracks().forEach((t) => t.stop());
    if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify({ type: 'end' })); else { this.tell({ ended: '', listening: false, hearing: '' }); this.close(); }
  }

  close(): void {
    this.over = true;
    this.stream?.getTracks().forEach((t) => t.stop());
    this.ws?.close();
    if (this.ctx && this.ctx.state !== 'closed') void this.ctx.close();
  }
}

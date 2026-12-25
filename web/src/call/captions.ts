// The words on the call screen. The server decides what was said. The browser only shows it, in step with the sound.

export interface Line { who: 'agent' | 'caller'; text: string }
export type FromServer =
  | { type: 'ready'; call: string; agent: string; longest: number; used: number }
  | { type: 'lines'; lines: Line[] }
  | { type: 'speaking'; turn: number }
  | { type: 'say'; turn: number; text: string }
  | { type: 'spoken'; turn: number; ms: number }
  | { type: 'stop'; turn: number }
  | { type: 'hearing'; text: string }
  | { type: 'notice'; text: string }
  | { type: 'ended'; why: string; text: string; result: string | null };

/** `reply` is all of what the agent is saying now, and `whole` how long it lasts, once that is known. */
export interface Captions { lines: Line[]; hearing: string; turn: number; reply: string; whole: number }
export const opening: Captions = { lines: [], hearing: '', turn: 0, reply: '', whole: 0 };

export function captions(now: Captions, m: FromServer): Captions {
  switch (m.type) {
    case 'lines': return { ...now, lines: m.lines, hearing: '', reply: '', whole: 0 };
    case 'speaking': return { ...now, turn: m.turn, reply: '', whole: 0, hearing: '' };
    case 'say': return m.turn === now.turn ? { ...now, reply: `${now.reply} ${m.text}`.trim() } : now;
    case 'spoken': return m.turn === now.turn ? { ...now, whole: m.ms } : now;
    case 'hearing': return { ...now, hearing: m.text };
    default: return now;
  }
}

/** How long words take to say, with pauses. The server counts in the same way in speech.py. */
const weight = (text: string) => text.length + 6 * (text.match(/[.?!]/g)?.length ?? 0) + 3 * (text.match(/,/g)?.length ?? 0);

/** The words of the reply that fit in the sound played so far. */
export function wordsPlayed({ reply, whole }: Captions, played: number): string {
  const share = played / Math.max(whole || 70 * weight(reply), 1);
  if (share >= 1) return reply;
  let kept = '';
  for (const word of reply.split(' ')) {
    const longer = `${kept} ${word}`.trim();
    if (weight(longer.replace(/[.?!,]+$/, '')) > share * weight(reply)) break;
    kept = longer;
  }
  return kept;
}

import type { Tone } from '@/ui/kit';

// What the server sends about an agent, and the few rules the screens need to show it.
export interface Service { name: string; minutes: number; price: number | null }
export interface Fact { topic: string; value: string }
export interface Handover { when: string; to: string; phone: string | null }
export type Hours = Record<string, [string, string] | null>;
export type Language = 'en' | 'hi' | 'mr';
export interface Content { name: string; role: string; greeting: string; job_text: string; duties: string[]; hours: Hours | null; services: Service[]; facts: Fact[]; limits: string[]; actions: string[]; handover: Handover[]; voice: string; languages: Language[] }
export interface PhoneNumber { id: number; number: string; status: string; demo: boolean; agent: string | null; agent_id: number | null }
export interface Missing { topic: string; question: string; why: string }
export interface Agent {
  id: number; step: number; version: number; version_id: number; status: string; content: Content; spoken_greeting: string; facts: Fact[]; missing: Missing[];
  number: PhoneNumber | null; live_version: number | null; business: string; approved: boolean; versions: { number: number; status: string; created_at: string }[];
}
export interface Choices { actions: { id: string; label: string; explains: string; always: boolean }[]; voices: Voice[]; languages: { id: Language; name: string }[]; usual_voice: string; temporary_voice: string; voices_ready: boolean }
export interface Voice { id: string; name: string; style: string; accent: string }
export interface Check { id: string; name: string; must: string; done: number; of: number; passed: boolean | null; caller: string; agent: string; real_ai: boolean; fix: { text: string; step: number; apply: boolean } | null }
export interface Checks { version: number; status: string; running: boolean; trouble: string; checks: Check[]; can_start: boolean }

export const STATUS: Record<string, [Tone, string]> = {
  live: ['good', 'Live'], paused: ['warn', 'Paused'], failed: ['bad', 'Checks not passed'], passed: ['good', 'Checks passed'], checking: ['warn', 'Being checked'], retired: ['plain', 'Retired'], draft: ['plain', 'Draft'], 'facts approved': ['plain', 'Draft'],
};
export const statusOf = (status: string): [Tone, string] => STATUS[status] ?? ['plain', 'Not live'];

export const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
/** "10:00:00" as "10 am" and "10:30:00" as "10:30 am". */
export function clock(time: string): string {
  const [h, minutes] = time.split(':').map(Number);
  return `${h % 12 || 12}${minutes ? `:${String(minutes).padStart(2, '0')}` : ''} ${h < 12 ? 'am' : 'pm'}`;
}
/** One line for the card: "Tuesday to Sunday, 10 am to 8 pm". */
export function hoursLine(hours: Hours | null): string {
  if (!hours) return '';
  const groups: { from: number; to: number; at: string }[] = [];
  for (let d = 0; d < 7; d++) {
    const open = hours[d];
    if (!open) continue;
    const at = `${clock(open[0])} to ${clock(open[1])}`;
    const last = groups.at(-1);
    if (last && last.to === d - 1 && last.at === at) last.to = d; else groups.push({ from: d, to: d, at });
  }
  return groups.map((g) => `${g.from === g.to ? DAYS[g.from] : `${DAYS[g.from]} ${g.to === g.from + 1 ? 'and' : 'to'} ${DAYS[g.to]}`}, ${g.at}`).join('; ');
}

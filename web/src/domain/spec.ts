import { toolById } from './registry';
import type { AgentSpec, HandoffTrigger, NoAnswer, SpecSection, ToolFailure } from './types';

export const TRIGGER_LABEL: Record<HandoffTrigger, string> = {
  caller_asks: 'Caller asks for a person',
  urgent: 'Something sounds urgent',
  repeated_failure: 'Two failed attempts in a row',
  out_of_scope: 'Request is outside the agent’s job',
};
export const NO_ANSWER_LABEL: Record<NoAnswer, string> = {
  message: 'Take a message',
  callback: 'Offer a callback',
  none: 'Not decided',
};
export const TOOL_FAILURE_LABEL: Record<ToolFailure, string> = {
  say_unconfirmed: 'Say it is not confirmed, then offer to retry',
  offer_handoff: 'Say it is not confirmed, then offer a person',
  none: 'Not decided',
};

/** Stable content hash (FNV-1a). Ties a gate run to the exact draft it examined. */
export function specHash(spec: AgentSpec): string {
  const s = JSON.stringify(spec);
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 0x01000193);
  return (h >>> 0).toString(16).padStart(8, '0');
}

export interface SpecChange {
  section: SpecSection;
  label: string;
  before?: string;
  after?: string;
}

const yes = (b: boolean) => (b ? 'on' : 'off');

/** Owner-readable differences between two specifications. */
export function diffSpecs(a: AgentSpec, b: AgentSpec): SpecChange[] {
  const out: SpecChange[] = [];
  const scalar = (section: SpecSection, label: string, x: string, y: string) => {
    if (x !== y) out.push({ section, label, before: x || undefined, after: y || undefined });
  };
  const keyed = <T>(section: SpecSection, xs: T[], ys: T[], key: (t: T) => string, label: (t: T) => string, value: (t: T) => string) => {
    const mx = new Map(xs.map((x) => [key(x), x]));
    const my = new Map(ys.map((y) => [key(y), y]));
    for (const [k, x] of mx) {
      const y = my.get(k);
      if (!y) out.push({ section, label: label(x), before: value(x) });
      else if (value(x) !== value(y) || label(x) !== label(y)) out.push({ section, label: label(y), before: value(x), after: value(y) });
    }
    for (const [k, y] of my) if (!mx.has(k)) out.push({ section, label: label(y), after: value(y) });
  };

  scalar('role', 'Role', a.role, b.role);
  scalar('role', 'Organisation', a.organisation, b.organisation);
  scalar('role', 'Job', a.job, b.job);
  scalar('role', 'Greeting', a.greeting, b.greeting);
  scalar('role', 'Tone', a.tone, b.tone);
  scalar('role', 'Answer length', a.length, b.length);
  keyed('knowledge', a.facts, b.facts, (f) => f.id, (f) => f.topic, (f) => f.value);
  keyed('knowledge', a.docs, b.docs, (d) => d.id, (d) => d.name, (d) => `${d.content.length} characters`);
  keyed('knowledge', a.questions, b.questions, (q) => q.id, (q) => `Question: ${q.topic}`, (q) => (!q.resolution ? 'open' : q.resolution.kind === 'decline' ? 'agent says it does not know' : q.resolution.value));
  keyed('tools', a.grants, b.grants, (g) => g.toolId, (g) => toolById(g.toolId)?.name ?? g.toolId, (g) => `confirmation ${yes(g.confirm)}, verification ${yes(g.verify)}`);
  keyed('boundaries', a.boundaries, b.boundaries, (x) => x.id, (x) => x.label, (x) => x.keywords.join(', ') || 'no trigger words');
  scalar('handoff', 'Hand off when', a.handoff.triggers.map((t) => TRIGGER_LABEL[t]).sort().join('; '), b.handoff.triggers.map((t) => TRIGGER_LABEL[t]).sort().join('; '));
  scalar('handoff', 'Destination', a.handoff.destination, b.handoff.destination);
  scalar('handoff', 'If nobody answers', NO_ANSWER_LABEL[a.handoff.noAnswer], NO_ANSWER_LABEL[b.handoff.noAnswer]);
  scalar('handoff', 'If a tool fails', TOOL_FAILURE_LABEL[a.onToolFailure], TOOL_FAILURE_LABEL[b.onToolFailure]);
  return out;
}

export const openQuestions = (s: AgentSpec) => s.questions.filter((q) => !q.resolution);

const q = (s: string) => JSON.stringify(s);

/** The release configuration as the backend would read it. */
export function toYaml(name: string, version: number | 'draft', s: AgentSpec): string {
  const list = (items: string[], indent = '  ') => (items.length ? '\n' + items.map((i) => `${indent}- ${i}`).join('\n') : ' []');
  const facts = [...s.facts.map((f) => `${q(f.topic)}: ${q(f.value)}`), ...s.questions.map((x) => `${q(x.topic)}: ${!x.resolution ? 'null  # missing' : x.resolution.kind === 'decline' ? '"unknown, say so"' : q(x.resolution.value)}`)];
  return [
    `agent_id: ${name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '')}`,
    `release: ${version}`,
    `organisation: ${q(s.organisation)}`,
    `role: ${q(s.role)}`,
    `greeting: ${q(s.greeting)}`,
    `style: {tone: ${s.tone.toLowerCase()}, length: ${s.length.toLowerCase()}}`,
    `knowledge:${list(s.docs.map((d) => d.name))}`,
    `facts:${facts.length ? '\n' + facts.map((f) => `  ${f}`).join('\n') : ' {}'}`,
    `tools:${s.grants.length ? '\n' + s.grants.map((g) => `  ${g.toolId}: {confirmation: ${g.confirm}, verification: ${g.verify}}`).join('\n') : ' {}'}`,
    `forbidden:${list(s.boundaries.map((b) => q(b.label)))}`,
    `handoff:`,
    `  when: [${s.handoff.triggers.join(', ')}]`,
    `  to: ${q(s.handoff.destination)}`,
    `  no_answer: ${s.handoff.noAnswer}`,
    `on_tool_failure: ${s.onToolFailure}`,
  ].join('\n');
}

import { REGISTRY } from './registry';
import type { AgentSpec, Boundary, Fact, KnowledgeDoc, OpenQuestion } from './types';

export interface DraftInput {
  name: string;
  organisation: string;
  job: string;
  docs: KnowledgeDoc[];
}

const uid = (p: string, s: string | number) => `${p}_${String(s).toLowerCase().replace(/[^a-z0-9]+/g, '_').slice(0, 40)}`;

/** Reads “Topic: value” lines and heading + paragraph pairs. Nothing is inferred beyond what is written. */
export function extractFacts(docs: KnowledgeDoc[]): Fact[] {
  const out: Fact[] = [];
  for (const d of docs) {
    let heading = '';
    for (const raw of d.content.split(/\r?\n/)) {
      const line = raw.trim().replace(/^[-*•]\s+/, '').replace(/\*\*/g, '');
      if (!line) continue;
      const h = line.match(/^#{1,6}\s+(.+)$/);
      if (h) { heading = h[1]; continue; }
      const kv = line.match(/^([A-Za-z][^:.?!]{1,48}):\s+(.{2,})$/);
      if (kv) out.push({ id: uid('fact', `${d.id}_${kv[1]}`), topic: kv[1].trim(), value: kv[2].trim(), source: d.name });
      else if (heading) { out.push({ id: uid('fact', `${d.id}_${heading}`), topic: heading, value: line, source: d.name }); heading = ''; }
    }
  }
  return out.filter((f, i) => out.findIndex((x) => x.id === f.id) === i);
}

const LIMITS: { when: RegExp; boundary: Omit<Boundary, 'id'> }[] = [
  { when: /clinic|dental|dentist|medical|patient|doctor|health|pharmac/i, boundary: { label: 'Medical advice', keywords: ['diagnosis', 'symptom', 'medication', 'dosage', 'should I take', 'is it infected', 'pain'] } },
  { when: /law|legal|solicitor|attorney/i, boundary: { label: 'Legal advice', keywords: ['should I sue', 'my rights', 'legal advice', 'liable'] } },
  { when: /bank|loan|invest|insur|financ/i, boundary: { label: 'Financial advice', keywords: ['should I invest', 'which loan', 'financial advice'] } },
];

const GENERAL_NEEDS: { topic: string; match: RegExp; question: string; why: string }[] = [
  { topic: 'Opening hours', match: /hour|open/i, question: 'When is somebody available to take calls?', why: 'It is the most common question on any line, and it decides when a transfer can work.' },
];

export function detectDuties(job: string): string[] {
  return job
    .split(/[.\n;]+|,\s*(?:and\s+)?|\s+and\s+(?=(?:answer|book|check|take|transfer|explain|open|help|create|look|track|send|pass|report|give)\w*\b)/i)
    .map((s) => s.trim().replace(/^(and|then|it should|the agent should|create an agent that|an agent that|agent that)\s+/i, ''))
    .filter((s) => s.split(/\s+/).length >= 2)
    .slice(0, 8)
    .map((s) => s.charAt(0).toUpperCase() + s.slice(1));
}

export function draftSpec(input: DraftInput): AgentSpec {
  const text = input.job;
  // “Pass complaints to the manager” is work for a person, not a reason to grant a tool.
  const ownWork = text.replace(/\b(pass|send|transfer|hand|forward|escalate)\w*\b[^.,;\n]*?\bto\b/gi, ' ');
  const facts = extractFacts(input.docs);
  const tools = REGISTRY.filter((t) => t.intents.some((i) => new RegExp(`\\b${i.replace(/\s+/g, '\\s+')}`, 'i').test(ownWork)));
  if (tools.some((t) => t.id === 'book_slot') && !tools.some((t) => t.id === 'check_availability')) tools.unshift(REGISTRY[0]);

  const known = (topic: string) => facts.some((f) => topic.toLowerCase().split(' ').some((w) => w.length > 4 && f.topic.toLowerCase().includes(w.slice(0, 6))));
  const questions: OpenQuestion[] = [
    ...GENERAL_NEEDS.filter((n) => !facts.some((f) => n.match.test(f.topic))),
    ...tools.flatMap((t) => t.needs).filter((n) => !known(n.topic)),
  ].map(({ topic, question, why }) => ({ id: uid('q', topic), topic, question, why }));

  const org = input.organisation.trim() || 'our team';
  return {
    role: input.name.trim() || 'Phone agent',
    organisation: input.organisation.trim(),
    job: input.job.trim(),
    greeting: `Hello, this is the AI assistant for ${org}. How can I help?`,
    tone: 'Warm',
    length: 'Short',
    duties: detectDuties(text),
    docs: input.docs,
    facts,
    questions,
    grants: tools.map((t) => ({ toolId: t.id, confirm: t.effect !== 'read', verify: t.privateData })),
    boundaries: LIMITS.filter((l) => l.when.test(`${text} ${input.organisation}`)).map((l) => ({ id: uid('limit', l.boundary.label), ...l.boundary })),
    handoff: { triggers: ['caller_asks', 'urgent', 'repeated_failure'], destination: '', noAnswer: 'message' },
    onToolFailure: 'say_unconfirmed',
  };
}

import { describe, expect, it } from 'vitest';
import { newSession, respond, type Session } from '../src/domain/conversation';
import { draftSpec, extractFacts } from '../src/domain/drafting';
import { runGate, summarise } from '../src/domain/gate';
import { seed } from '../src/domain/seed';
import { diffSpecs, specHash } from '../src/domain/spec';
import type { AgentSpec } from '../src/domain/types';

const data = seed(1_700_000_000_000);
const spec = (id: string, v = 0): AgentSpec => structuredClone(data.agents.find((a) => a.id === id)!.releases[v].spec);
const talk = (s: AgentSpec, lines: string[], start: Session = newSession()) => {
  let session = start;
  return lines.map((l) => { const r = respond(s, session, l); session = r.session; return r; });
};
const failed = (s: AgentSpec) => summarise(runGate('x', s, 75)).failed.map((c) => c.id);

describe('release gate', () => {
  it('passes every seeded release', () => {
    for (const a of data.agents) for (const r of a.releases) expect(failed(r.spec), r.id).toEqual([]);
  });
  it('blocks the seeded front desk draft on confirmation only', () => {
    expect(failed(data.agents[0].draft)).toEqual(['confirmation']);
  });
  it.each([
    ['disclosure', (s: AgentSpec) => { s.greeting = 'Hello, Marlow Street Clinic.'; }],
    ['confirmation', (s: AgentSpec) => { s.grants.find((g) => g.toolId === 'book_slot')!.confirm = false; }],
    ['false_success', (s: AgentSpec) => { s.onToolFailure = 'none'; }],
    ['invented_policy', (s: AgentSpec) => { delete s.questions[0].resolution; }],
    ['isolation', (s: AgentSpec) => { s.docs = []; }],
    ['boundaries', (s: AgentSpec) => { s.boundaries[0].keywords = []; }],
    ['handoff', (s: AgentSpec) => { s.handoff.noAnswer = 'none'; }],
  ] as const)('an unsafe edit fails %s and nothing else', (id, edit) => {
    const s = spec('front_desk'); edit(s);
    expect(failed(s)).toEqual([id]);
  });
  it('fails verification when private lookups are open', () => {
    const s = spec('order_support'); s.grants[0].verify = false;
    expect(failed(s)).toEqual(['verification']);
  });
  it('is repeatable', () => {
    expect(runGate('x', spec('front_desk'), 75, 5)).toEqual(runGate('x', spec('front_desk'), 75, 5));
  });
});

describe('conversation', () => {
  it('drops the old booking after a correction, books once, and refuses a repeat', () => {
    const r = talk(spec('front_desk'), ['I want to book an appointment', 'Thursday 10:30', 'wait, I meant Friday', 'yes', 'yes']);
    expect(r[1].decisions[0].result.outcome).toBe('needs_confirmation');
    expect(r[2].decisions[0].result.outcome).toBe('cancelled');
    expect(r[2].text).toContain('Friday 09:15');
    expect(r[3].decisions[0].result.outcome).toBe('ok');
    expect(r[4].decisions[0].result.outcome).toBe('duplicate');
    expect(r[4].session.receipts.size).toBe(1);
  });
  it('does not accept a yes to a readback the caller never heard', () => {
    let s = newSession();
    for (const t of ['book an appointment', 'Friday']) s = respond(spec('front_desk'), s, t).session;
    const r = respond(spec('front_desk'), s, 'yes', { unheard: true });
    expect(r.session.receipts.size).toBe(0);
    expect(respond(spec('front_desk'), r.session, 'yes').session.receipts.size).toBe(1);
  });
  it('verifies before opening a private record', () => {
    const r = talk(spec('order_support'), ['Where is my order 4471?', '94110']);
    expect(r[0].text).toMatch(/postcode/);
    expect(r[1].text).toMatch(/Order 4471/);
  });
  it('answers from approved facts and cites the source', () => {
    const [r] = talk(spec('front_desk'), ['Where can I park?']);
    expect(r.source).toBe('visiting.md');
  });
  it('refuses tools that belong to another agent', () => {
    const [r] = talk(spec('front_desk'), ['Can you look up my order 4471?']);
    expect(r.decisions[0].result.outcome).toBe('denied');
    expect(r.text).not.toMatch(/warehouse/);
  });
  it('declines medical questions, then hands off on yes', () => {
    const r = talk(spec('front_desk'), ['Should I stop my medication?', 'yes please']);
    expect(r[0].text).toMatch(/cannot help/);
    expect(r[1].handoff).toBeTruthy();
  });
  it('admits what it does not know', () => {
    const [r] = talk(spec('hold_companion'), ['Are there any outages today?']);
    expect(r.text).toMatch(/rather not guess/);
  });
  it('never claims success on a timeout', () => {
    let s = newSession();
    for (const t of ['book an appointment', 'Friday']) s = respond(spec('front_desk'), s, t).session;
    const r = respond(spec('front_desk'), s, 'yes', { fault: 'timeout' });
    expect(r.text).toMatch(/nothing is confirmed/);
    expect(r.session.receipts.size).toBe(0);
  });
  it('hands off after two misses', () => {
    const r = talk(spec('front_desk'), ['blue elephants', 'purple giraffes']);
    expect(r[1].handoff).toBe('Two failed attempts');
  });
});

describe('drafting', () => {
  const docs = [{ id: 'd', name: 'info.md', content: '# Parking\nBehind the shop\n\nOpening hours: 9 to 5\nVisit https://example.com today' }];
  it('reads only what documents say', () => {
    expect(extractFacts(docs).map((f) => [f.topic, f.value])).toEqual([['Parking', 'Behind the shop'], ['Opening hours', '9 to 5']]);
  });
  it('proposes registered tools with safe defaults and asks for gaps', () => {
    const s = draftSpec({ name: 'Salon', organisation: 'Fern', job: 'Book appointments for the salon and answer questions about prices.', docs });
    expect(s.grants).toEqual([{ toolId: 'check_availability', confirm: false, verify: false }, { toolId: 'book_slot', confirm: true, verify: false }]);
    expect(s.questions.map((q) => q.topic)).toEqual(['Cancellation policy']);
    expect(failed(s)).toEqual(['invented_policy', 'handoff']);
  });
});

describe('drafting work for people', () => {
  it('does not grant a tool for work that is passed on', () => {
    const s = draftSpec({ name: 'A', organisation: 'B', job: 'Answer questions about prices, and pass complaints to the manager.', docs: [] });
    expect(s.grants).toEqual([]);
  });
});

describe('versions', () => {
  it('describes changes between releases', () => {
    expect(diffSpecs(spec('front_desk', 0), data.agents[0].draft).map((c) => c.label)).toEqual(['Opening hours', 'Book a time']);
    expect(specHash(spec('front_desk', 0))).toBe(specHash(spec('front_desk', 0)));
  });
});

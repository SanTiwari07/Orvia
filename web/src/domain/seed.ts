import { perform, SCRIPTS } from './calls';
import { runGate } from './gate';
import type { Agent, AgentSpec, Call, Handoff, KnowledgeDoc, PhoneLine, Release, WorkspaceSettings } from './types';

const MIN = 60_000, HOUR = 60 * MIN, DAY = 24 * HOUR;

const doc = (id: string, name: string, content: string): KnowledgeDoc => ({ id, name, content });

export const DEFAULT_SETTINGS: WorkspaceSettings = {
  name: 'Demo workspace', operator: 'You', fallbackLine: '+1 415 555 0100', targetMs: 1500, retentionDays: 30, storeTranscripts: true, softThreshold: 75,
};

const clinic: AgentSpec = {
  role: 'Front desk', organisation: 'Marlow Street Clinic',
  job: 'Answer calls for the clinic, explain opening hours and services, check open times, book visits, and pass medical questions to a nurse.',
  greeting: 'Hello, this is the AI assistant for Marlow Street Clinic. How can I help?',
  tone: 'Warm', length: 'Short',
  duties: ['Answer questions about hours, services and visiting', 'Check open times', 'Book visits', 'Pass medical questions to a nurse'],
  docs: [
    doc('hours', 'hours.md', 'Opening hours: Monday to Friday 8 until 6, Saturday 9 until 1\nBank holidays: Closed'),
    doc('visiting', 'visiting.md', 'Address: 18 Marlow Street, corner of Cooper Lane\nParking: Six free spaces behind the building, off Cooper Lane'),
  ],
  facts: [
    { id: 'f_hours', topic: 'Opening hours', value: 'We are open Monday to Friday 8 until 6, and Saturday 9 until 1', source: 'hours.md' },
    { id: 'f_hol', topic: 'Bank holidays', value: 'We are closed on bank holidays', source: 'hours.md' },
    { id: 'f_addr', topic: 'Address', value: 'We are at 18 Marlow Street, on the corner of Cooper Lane', source: 'visiting.md' },
    { id: 'f_park', topic: 'Parking', value: 'There are six free spaces behind the building, off Cooper Lane', source: 'visiting.md' },
  ],
  questions: [{ id: 'q_cancel', topic: 'Cancellation policy', question: 'How much notice do callers need to give to cancel or move a booking?', why: 'Callers ask this while booking. Without an answer the agent has nothing to quote.', resolution: { kind: 'answer', value: 'Please give us 24 hours of notice to cancel or move a booking' } }],
  grants: [{ toolId: 'check_availability', confirm: false, verify: false }, { toolId: 'book_slot', confirm: true, verify: false }],
  boundaries: [{ id: 'l_med', label: 'Medical advice', keywords: ['medication', 'tablets', 'symptom', 'diagnosis', 'dosage', 'dizzy'] }],
  handoff: { triggers: ['caller_asks', 'urgent', 'repeated_failure', 'out_of_scope'], destination: 'the nurse desk', noAnswer: 'message' },
  onToolFailure: 'offer_handoff',
};

const orders: AgentSpec = {
  role: 'Order support', organisation: 'Parcel & Pine',
  job: 'Help customers find out where an order is, explain delivery, and open a ticket when something arrives damaged. Refund decisions go to a person.',
  greeting: 'Hi, you have reached Parcel and Pine. I am an automated assistant. What can I do for you?',
  tone: 'Neutral', length: 'Short',
  duties: ['Look up an order for a verified customer', 'Explain delivery times', 'Open a ticket for damaged items', 'Send refund decisions to a person'],
  docs: [doc('delivery', 'delivery.md', 'Delivery times: Three to five working days\nAddress changes: Not possible once an order has shipped')],
  facts: [
    { id: 'f_del', topic: 'Delivery times', value: 'Standard delivery takes three to five working days', source: 'delivery.md' },
    { id: 'f_chg', topic: 'Address changes', value: 'Once an order has shipped the address cannot be changed, but the courier can hold it at a pickup point', source: 'delivery.md' },
    { id: 'f_hrs', topic: 'Opening hours', value: 'The orders team is available on weekdays, 9 until 5', source: 'Owner' },
  ],
  questions: [{ id: 'q_resp', topic: 'Response time', question: 'How soon does the team respond to a new ticket?', why: 'Callers will ask what happens next.', resolution: { kind: 'answer', value: 'The team replies within one working day' } }],
  grants: [{ toolId: 'lookup_order', confirm: false, verify: true }, { toolId: 'create_ticket', confirm: true, verify: false }],
  boundaries: [{ id: 'l_ref', label: 'Refund decisions', keywords: ['refund', 'money back', 'compensation'] }],
  handoff: { triggers: ['caller_asks', 'repeated_failure', 'out_of_scope'], destination: 'the orders team', noAnswer: 'callback' },
  onToolFailure: 'say_unconfirmed',
};

const hold: AgentSpec = {
  role: 'Hold companion', organisation: 'Northgate Support',
  job: 'Keep callers company while the support team is busy. Answer simple questions, note the problem, and arrange a callback if they cannot wait.',
  greeting: 'Hello, I am the AI assistant for Northgate Support. The team is on other calls. I can answer questions or arrange a callback while you wait.',
  tone: 'Warm', length: 'Balanced',
  duties: ['Answer simple questions during a hold', 'Note the problem for the engineer', 'Arrange a callback'],
  docs: [doc('desk', 'support-desk.md', 'Opening hours: Every day, 7 until 10 in the evening\nStatus page: status.northgate.example')],
  facts: [
    { id: 'f_h', topic: 'Opening hours', value: 'The support desk is open every day from 7 in the morning until 10 at night', source: 'support-desk.md' },
    { id: 'f_s', topic: 'Status page', value: 'Service status is published at status.northgate.example', source: 'support-desk.md' },
  ],
  questions: [{ id: 'q_out', topic: 'Outages', question: 'Can the agent talk about current outages?', why: 'Callers on hold often ask whether a problem is already known.', resolution: { kind: 'decline' } }],
  grants: [{ toolId: 'request_callback', confirm: true, verify: false }],
  boundaries: [{ id: 'l_sec', label: 'Password resets', keywords: ['password', 'reset my login', 'two-factor'] }],
  handoff: { triggers: ['caller_asks', 'urgent', 'repeated_failure'], destination: 'the support desk', noAnswer: 'callback' },
  onToolFailure: 'offer_handoff',
};

const building: AgentSpec = {
  role: 'Building helpdesk', organisation: 'Harbour House',
  job: 'Take calls from tenants, report faults to the maintenance team, and explain building access.',
  greeting: 'Hello, this is the AI assistant for Harbour House. How can I help?',
  tone: 'Neutral', length: 'Short',
  duties: ['Report faults to the maintenance team', 'Explain building access'],
  docs: [doc('access', 'access-guide.md', 'Building access: Use your key card at the east entrance, any time\nDeliveries: Loading bay, weekdays 7 until 4')],
  facts: [
    { id: 'f_a', topic: 'Building access', value: 'Use your key card at the east entrance, at any time', source: 'access-guide.md' },
    { id: 'f_d', topic: 'Deliveries', value: 'Deliveries go to the loading bay on weekdays, 7 until 4', source: 'access-guide.md' },
  ],
  questions: [
    { id: 'q_hours', topic: 'Opening hours', question: 'When is somebody available to take calls?', why: 'It is the most common question on any line, and it decides when a transfer can work.' },
    { id: 'q_rt', topic: 'Response time', question: 'How soon does the team respond to a new ticket?', why: 'Callers will ask what happens next.' },
  ],
  grants: [{ toolId: 'create_ticket', confirm: true, verify: false }],
  boundaries: [],
  handoff: { triggers: ['caller_asks', 'urgent', 'repeated_failure'], destination: '', noAnswer: 'message' },
  onToolFailure: 'say_unconfirmed',
};

const without = (s: AgentSpec, f: (c: AgentSpec) => void) => { const c = structuredClone(s); f(c); return c; };

export interface SeedData { agents: Agent[]; lines: PhoneLine[]; calls: Call[]; handoffs: Handoff[]; settings: WorkspaceSettings }

export function emptyWorkspace(): SeedData {
  return { agents: [], lines: seedLines().map((l) => ({ ...l, releaseId: null, history: [] })), calls: [], handoffs: [], settings: { ...DEFAULT_SETTINGS } };
}

const seedLines = (): PhoneLine[] => [
  { id: 'line_a', number: '+1 415 555 0142', label: 'Clinic main line', releaseId: null, history: [] },
  { id: 'line_b', number: '+1 415 555 0167', label: 'Order enquiries', releaseId: null, history: [] },
  { id: 'line_c', number: '+1 628 555 0119', label: 'Support overflow', releaseId: null, history: [] },
  { id: 'line_d', number: '+1 628 555 0184', label: 'Spare', releaseId: null, history: [] },
];

export function seed(now = Date.now()): SeedData {
  const release = (agentId: string, version: number, spec: AgentSpec, ago: number, approvedBy: string, note: string): Release => ({
    id: `${agentId}_v${version}`, agentId, version, spec, approvedBy, approvedAt: now - ago, note, run: runGate(agentId, spec, DEFAULT_SETTINGS.softThreshold, now - ago - 4 * MIN),
  });
  const cv1 = without(clinic, (s) => { s.facts = s.facts.filter((f) => f.id !== 'f_park'); s.facts[0].value = 'We are open Monday to Friday 8 until 6'; s.handoff.triggers = ['caller_asks', 'urgent']; });
  const cv2 = without(clinic, (s) => { s.handoff.triggers = ['caller_asks', 'urgent']; });
  const clinicDraft = without(clinic, (s) => { s.facts[0].value = 'We are open Monday to Friday 8 until 7, and Saturday 9 until 1'; s.grants[1].confirm = false; });
  const ov1 = without(orders, (s) => { s.boundaries = [{ id: 'l_ref', label: 'Refund decisions', keywords: ['refund'] }]; s.onToolFailure = 'offer_handoff'; });

  const agents: Agent[] = [
    { id: 'front_desk', name: 'Front desk', cord: 'vermilion', draft: clinicDraft, draftUpdatedAt: now - 52 * MIN, runs: [runGate('front_desk', clinicDraft, 75, now - 48 * MIN)], releases: [release('front_desk', 3, clinic, 3 * DAY, 'Priya N.', 'Hand off when a request is outside the job'), release('front_desk', 2, cv2, 9 * DAY, 'Priya N.', 'Saturday hours and parking'), release('front_desk', 1, cv1, 16 * DAY, 'Tomas R.', 'First release')] },
    { id: 'order_support', name: 'Order support', cord: 'cobalt', draft: structuredClone(orders), draftUpdatedAt: now - 2 * DAY, runs: [], releases: [release('order_support', 2, orders, 2 * DAY, 'Tomas R.', 'Catch more ways of asking for a refund'), release('order_support', 1, ov1, 11 * DAY, 'Tomas R.', 'First release')] },
    { id: 'hold_companion', name: 'Hold companion', cord: 'moss', draft: structuredClone(hold), draftUpdatedAt: now - 5 * DAY, runs: [], releases: [release('hold_companion', 1, hold, 5 * DAY, 'Priya N.', 'First release')] },
    { id: 'building_helpdesk', name: 'Building helpdesk', cord: 'ochre', draft: building, draftUpdatedAt: now - 3 * HOUR, runs: [], releases: [] },
  ];
  for (const a of agents) if (!a.runs.length && a.releases.length) a.runs = [a.releases[0].run];

  const lines = seedLines();
  lines[0].releaseId = 'front_desk_v3';
  lines[0].history = [{ at: now - 3 * DAY + 5 * MIN, releaseId: 'front_desk_v3', by: 'Priya N.' }, { at: now - 9 * DAY + 8 * MIN, releaseId: 'front_desk_v2', by: 'Priya N.' }, { at: now - 16 * DAY + HOUR, releaseId: 'front_desk_v1', by: 'Tomas R.' }];
  lines[1].releaseId = 'order_support_v2';
  lines[1].history = [{ at: now - 2 * DAY + 3 * MIN, releaseId: 'order_support_v2', by: 'Tomas R.' }, { at: now - 11 * DAY + HOUR, releaseId: 'order_support_v1', by: 'Tomas R.' }];
  lines[2].releaseId = 'hold_companion_v1';
  lines[2].history = [{ at: now - 5 * DAY + 20 * MIN, releaseId: 'hold_companion_v1', by: 'Priya N.' }];

  let n = 0;
  const call = (script: keyof typeof SCRIPTS, ago: number, caller: string, version?: number): Call => {
    n += 1;
    const lineIdx = ['correction', 'medical', 'hours', 'noanswer'].includes(script) ? 0 : ['order', 'timeout', 'refund', 'dropped'].includes(script) ? 1 : 2;
    const agent = agents[lineIdx];
    const v = version ?? agent.releases[0].version;
    const { events, duration } = perform(SCRIPTS[script], n);
    return { id: `call_${String(1040 - n)}`, lineId: lines[lineIdx].id, agentId: agent.id, releaseId: `${agent.id}_v${v}`, version: v, caller, topic: SCRIPTS[script].topic, startedAt: now - ago, duration, outcome: SCRIPTS[script].outcome, events };
  };
  const calls = [
    call('correction', 9_000, '+1 510 555 0133'),
    call('order', 31_000, '+1 206 555 0148'),
    call('medical', 14 * MIN, '+1 415 555 0171'),
    call('refund', 38 * MIN, '+1 503 555 0126'),
    call('timeout', 71 * MIN, '+1 312 555 0190'),
    call('callback', 2.2 * HOUR, '+1 646 555 0112'),
    call('noanswer', 3.1 * HOUR, '+1 415 555 0155'),
    call('hours', 4 * HOUR, '+1 925 555 0108'),
    call('hold', 5.4 * HOUR, '+1 720 555 0139'),
    call('dropped', 7 * HOUR, '+1 206 555 0177'),
    call('correction', 26 * HOUR, '+1 415 555 0121'),
    call('order', 28 * HOUR, '+1 971 555 0164'),
    call('hours', 4.2 * DAY, '+1 510 555 0186', 2),
  ];
  const handoffs: Handoff[] = [
    { id: 'h1', callId: calls[2].id, agentId: 'front_desk', caller: calls[2].caller, at: calls[2].startedAt + 30_000, reason: 'Medical advice is outside this agent’s limits', request: 'Feels dizzy after starting new tablets on Monday. Wants to know whether to take the next one.', collected: [{ label: 'Started tablets', value: 'Monday' }, { label: 'Symptom described', value: 'Dizzy' }], completed: [], unresolved: 'Whether to take the next tablet', destination: 'Nurse desk', urgent: true, status: 'waiting' },
    { id: 'h2', callId: calls[3].id, agentId: 'order_support', caller: calls[3].caller, at: calls[3].startedAt + 55_000, reason: 'Refund decisions are outside this agent’s limits', request: 'Wants a refund today for a table with a split leg.', collected: [{ label: 'Order', value: '2209' }, { label: 'Problem', value: 'One leg is split' }], completed: ['Callback promised after the transfer was not answered'], unresolved: 'Approve or decline the refund', destination: 'Orders team', urgent: false, status: 'waiting' },
    { id: 'h3', callId: calls[6].id, agentId: 'front_desk', caller: calls[6].caller, at: calls[6].startedAt + 60_000, reason: 'Caller asked for a person', request: 'The invoice from the third lists the wrong visit.', collected: [{ label: 'Invoice date', value: 'The third' }], completed: ['Message taken after 25 seconds without an answer'], unresolved: 'Correct the invoice', destination: 'Front office', urgent: false, status: 'claimed', claimedBy: 'Priya N.' },
    { id: 'h4', callId: calls[8].id, agentId: 'hold_companion', caller: calls[8].caller, at: calls[8].startedAt + 50_000, reason: 'An engineer became available', request: 'Dashboard has been blank since about eight.', collected: [{ label: 'Problem', value: 'Blank dashboard' }, { label: 'Since', value: 'About eight' }], completed: [], unresolved: 'Find out why the dashboard is blank', destination: 'Support desk', urgent: false, status: 'resolved', claimedBy: 'Tomas R.', resolution: 'Restarted the reporting service' },
  ];
  for (const h of handoffs) calls.find((c) => c.id === h.callId)!.handoffId = h.id;
  return { agents, lines, calls, handoffs, settings: { ...DEFAULT_SETTINGS } };
}

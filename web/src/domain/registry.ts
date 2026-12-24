import type { ToolDef } from './types';

/** Tools the platform has implemented. Agents can only be granted tools from this list. */
export const REGISTRY: ToolDef[] = [
  {
    id: 'check_availability',
    name: 'Check availability',
    summary: 'Lists open times from a calendar.',
    effect: 'read',
    privateData: false,
    args: [{ id: 'service', label: 'Service', type: 'text', ask: 'What is the visit for?', example: 'check-up' }],
    intents: ['available', 'availability', 'open times', 'openings', 'free slot', 'free time', 'slots'],
    needs: [],
    result: 'Thursday 10:30, Thursday 15:00 and Friday 09:15 are open',
  },
  {
    id: 'book_slot',
    name: 'Book a time',
    summary: 'Reserves one open time for the caller.',
    effect: 'write',
    privateData: false,
    args: [{ id: 'slot', label: 'Time', type: 'choice', ask: 'I have Thursday 10:30, Thursday 15:00 or Friday 09:15. Which suits you?', options: ['Thursday 10:30', 'Thursday 15:00', 'Friday 09:15'] }],
    intents: ['book', 'appointment', 'schedule', 'reserve', 'reservation'],
    needs: [{ topic: 'Cancellation policy', question: 'How much notice do callers need to give to cancel or move a booking?', why: 'Callers ask this while booking. Without an answer the agent has nothing to quote.' }],
    result: 'Booked for {slot}',
    readback: 'book {slot}',
  },
  {
    id: 'lookup_order',
    name: 'Look up an order',
    summary: 'Reads the status of one order by its reference.',
    effect: 'read',
    privateData: true,
    args: [{ id: 'order', label: 'Order reference', type: 'reference', ask: 'What is the order reference? It is four digits.', pattern: '\\b\\d{4}\\b', example: '4471' }],
    intents: ['order', 'delivery', 'parcel', 'package', 'shipment', 'tracking', 'shipped'],
    needs: [{ topic: 'Delivery times', question: 'What delivery time should the agent quote for a standard order?', why: 'Status alone does not answer “when will it arrive?”' }],
    result: 'Order {order} left the warehouse yesterday and is due tomorrow',
  },
  {
    id: 'create_ticket',
    name: 'Open a ticket',
    summary: 'Records an issue for a team to follow up.',
    effect: 'write',
    privateData: false,
    args: [{ id: 'issue', label: 'Issue', type: 'text', ask: 'In a sentence, what should the team know?', example: 'Box arrived damaged' }],
    intents: ['ticket', 'problem', 'issue', 'complaint', 'fault', 'broken', 'damaged', 'repair', 'report'],
    needs: [{ topic: 'Response time', question: 'How soon does the team respond to a new ticket?', why: 'Callers will ask what happens next.' }],
    result: 'Ticket T-2083 opened',
    readback: 'open a ticket that says “{issue}”',
  },
  {
    id: 'request_callback',
    name: 'Request a callback',
    summary: 'Adds the caller to a callback list.',
    effect: 'write',
    privateData: false,
    args: [{ id: 'window', label: 'Window', type: 'choice', ask: 'Would this morning, this afternoon or tomorrow work better?', options: ['this morning', 'this afternoon', 'tomorrow'] }],
    intents: ['callback', 'call back', 'call me back', 'ring me'],
    needs: [],
    result: 'Callback requested for {window}',
    readback: 'request a callback for {window}',
  },
  {
    id: 'check_entitlement',
    name: 'Check an account',
    summary: 'Reads plan and status for a verified account holder.',
    effect: 'read',
    privateData: true,
    args: [{ id: 'account', label: 'Account number', type: 'reference', ask: 'What is the account number? It is six digits.', pattern: '\\b\\d{6}\\b', example: '208114' }],
    intents: ['account', 'plan', 'membership', 'subscription', 'balance'],
    needs: [],
    result: 'Account {account} is active on the Standard plan',
  },
  {
    id: 'send_summary',
    name: 'Send a text summary',
    summary: 'Texts the caller a short record of what was agreed.',
    effect: 'write',
    privateData: false,
    args: [],
    intents: ['text me', 'send me', 'sms', 'message me'],
    needs: [],
    result: 'Summary sent to the number on this call',
    readback: 'text a summary to the number you are calling from',
  },
];

export const toolById = (id: string) => REGISTRY.find((t) => t.id === id);

export const fill = (template: string, args: Record<string, string>) => template.replace(/\{(\w+)\}/g, (_, k) => args[k] ?? k);

export const EFFECT_LABEL = { read: 'Reads', write: 'Changes data', transfer: 'Transfers' } as const;

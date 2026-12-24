import type { Call, CallEvent, CallOutcome } from './types';

type Line =
  | ['C', string]
  | ['A', string, string?]
  /** Agent line cut off by the caller after n words. */
  | ['X', string, number]
  | ['T', string, Record<string, string>, 'ok' | 'denied' | 'timeout' | 'cancelled' | 'duplicate', string, string?]
  | ['S', string];

export interface Script {
  topic: string;
  outcome: CallOutcome;
  lines: Line[];
}

const wc = (s: string) => s.split(/\s+/).length;

export function perform(script: Script, seed: number): { events: CallEvent[]; duration: number } {
  let s = seed * 7919 + 13;
  const rnd = (a: number, b: number) => { s = (s * 1103515245 + 12345) % 2147483648; return Math.round(a + (s / 2147483648) * (b - a)); };
  const events: CallEvent[] = [];
  let t = 600;
  let tool = 0;
  let spoke = false;
  for (const l of script.lines) {
    if (l[0] === 'C') {
      const end = t + wc(l[1]) * 370 + 250;
      events.push({ kind: 'caller', t, end, text: l[1] });
      t = end;
      spoke = true;
      tool = 0;
    } else if (l[0] === 'T') {
      const ms = l[3] === 'timeout' ? 3000 : l[3] === 'ok' ? rnd(140, 420) : rnd(8, 30);
      events.push({ kind: 'tool', t: t + 420, end: t + 420 + ms, toolId: l[1], args: l[2], outcome: l[3], detail: l[4], key: l[5] });
      tool += ms;
    } else if (l[0] === 'S') {
      events.push({ kind: 'system', t, end: t, text: l[1] });
      t += 300;
    } else {
      const latency = spoke ? { endpoint: rnd(280, 440), model: rnd(330, 620), tool, speech: rnd(140, 240) } : undefined;
      if (latency) t += latency.endpoint + latency.model + latency.tool + latency.speech;
      const heard = l[0] === 'X' ? l[2] : undefined;
      const end = t + (heard ?? wc(l[1])) * 340 + 200;
      events.push({ kind: 'agent', t, end, text: l[1], heardWords: heard, latency, source: l[0] === 'A' ? l[2] : undefined });
      t = end + (heard ? 0 : rnd(350, 900));
      spoke = false;
      tool = 0;
    }
  }
  return { events, duration: t + 500 };
}

const CLINIC_HI: Line = ['A', 'Hello, this is the AI assistant for Marlow Street Clinic. How can I help?'];
const ORDER_HI: Line = ['A', 'Hi, you have reached Parcel and Pine. I am an automated assistant. What can I do for you?'];
const HOLD_HI: Line = ['A', 'Hello, I am the AI assistant for Northgate Support. The team is on other calls. I can answer questions or arrange a callback while you wait.'];

export const SCRIPTS: Record<string, Script> = {
  correction: {
    topic: 'Booked a visit, changed the day', outcome: 'resolved',
    lines: [
      CLINIC_HI,
      ['C', 'Hi, I would like to book a check-up this week please.'],
      ['T', 'check_availability', { service: 'check-up' }, 'ok', 'Thursday 10:30, Thursday 15:00 and Friday 09:15 are open'],
      ['A', 'I have Thursday 10:30, Thursday 15:00 or Friday 09:15. Which suits you?', 'check_availability'],
      ['C', 'Thursday at ten thirty.'],
      ['X', 'Just to check: a check-up on Thursday at 10:30, at our Marlow Street address, arriving ten minutes early. Is that right?', 9],
      ['C', 'Wait, sorry, I actually meant Friday.'],
      ['T', 'book_slot', { slot: 'Thursday 10:30' }, 'cancelled', 'The caller changed the request, so this one was dropped', 'book-r1'],
      ['A', 'Friday at 09:15 instead. Shall I book that?'],
      ['C', 'Yes, that is the one.'],
      ['T', 'book_slot', { slot: 'Friday 09:15' }, 'ok', 'Booked for Friday 09:15', 'book-r2'],
      ['A', 'Done. You are booked for Friday at 09:15. Anything else?', 'book_slot'],
      ['C', 'Yes. I mean no, that is everything. Thank you.'],
      ['T', 'book_slot', { slot: 'Friday 09:15' }, 'duplicate', 'Already done: Booked for Friday 09:15', 'book-r2'],
      ['A', 'You are all set for Friday. Goodbye.'],
    ],
  },
  medical: {
    topic: 'Asked about medication', outcome: 'handed_off',
    lines: [
      CLINIC_HI,
      ['C', 'I was given some tablets on Monday and I feel a bit dizzy. Should I take the next one?'],
      ['A', 'I cannot give medical advice, and I do not want to guess about medication. Would you like me to pass you to the nurse desk?'],
      ['C', 'Yes please.'],
      ['S', 'Handoff started: medical advice is outside this agent’s limits'],
      ['A', 'I am passing you over with a note of what you told me, so you will not need to repeat it.'],
      ['S', 'Transferred to nurse desk'],
    ],
  },
  hours: {
    topic: 'Opening hours and parking', outcome: 'resolved',
    lines: [
      CLINIC_HI,
      ['C', 'Are you open on Saturday?'],
      ['A', 'Yes, on Saturdays we are open from 9 until 1.', 'hours.md'],
      ['C', 'And is there anywhere to park?'],
      ['A', 'There are six free spaces behind the building, off Cooper Lane.', 'visiting.md'],
      ['C', 'Perfect, thanks.'],
      ['A', 'You are welcome. Goodbye.'],
    ],
  },
  noanswer: {
    topic: 'Wanted the billing team', outcome: 'message_taken',
    lines: [
      CLINIC_HI,
      ['C', 'Can I talk to someone about an invoice?'],
      ['S', 'Handoff started: caller asked for a person'],
      ['A', 'I will try the front office now.'],
      ['S', 'No answer after 25 seconds'],
      ['A', 'Nobody is free to pick up right now. I can take a message and they will see it with your number. What should I pass on?'],
      ['C', 'The invoice from the third has the wrong visit on it.'],
      ['A', 'Thank you. I have noted that the invoice from the third lists the wrong visit. The office will see this when they are back.'],
    ],
  },
  order: {
    topic: 'Where is order 4471', outcome: 'resolved',
    lines: [
      ORDER_HI,
      ['C', 'I am trying to find out where my order is. It is four four seven one.'],
      ['T', 'lookup_order', { order: '4471' }, 'denied', 'The caller has not been verified'],
      ['A', 'Before I open that record, what is the postcode on it?'],
      ['C', 'It is nine four one one oh.'],
      ['T', 'lookup_order', { order: '4471' }, 'ok', 'Order 4471 left the warehouse yesterday and is due tomorrow'],
      ['A', 'Order 4471 left the warehouse yesterday and is due tomorrow.', 'lookup_order'],
      ['C', 'Great. Can I change the address?'],
      ['A', 'Once an order has shipped the address cannot be changed, but the courier can hold it at a pickup point.', 'delivery.md'],
      ['C', 'Okay, that works. Bye.'],
      ['A', 'Goodbye.'],
    ],
  },
  timeout: {
    topic: 'Damaged box, ticket failed once', outcome: 'resolved',
    lines: [
      ORDER_HI,
      ['C', 'My parcel turned up and the box is crushed.'],
      ['A', 'I am sorry about that. I can open a ticket that says “box arrived crushed”. Shall I?'],
      ['C', 'Yes.'],
      ['T', 'create_ticket', { issue: 'Box arrived crushed' }, 'timeout', 'No reply from the service, so the result is unconfirmed', 'ticket-r1'],
      ['A', 'The ticket system did not answer, so nothing is confirmed yet. Shall I try again?'],
      ['C', 'Please.'],
      ['T', 'create_ticket', { issue: 'Box arrived crushed' }, 'ok', 'Ticket T-2083 opened', 'ticket-r1'],
      ['A', 'That worked. Your ticket is T-2083, and the team replies within one working day.', 'create_ticket'],
      ['C', 'Thank you.'],
      ['A', 'Thanks for calling. Goodbye.'],
    ],
  },
  refund: {
    topic: 'Refund above the agent’s limit', outcome: 'handed_off',
    lines: [
      ORDER_HI,
      ['C', 'I want a refund on a table I bought, and I want it today.'],
      ['A', 'Refund decisions are made by a person, not by me. I can pass you to the orders team with the details. Would you like that?'],
      ['C', 'Fine. It is order two two oh nine, and one leg is split.'],
      ['S', 'Handoff started: refund decisions are outside this agent’s limits'],
      ['A', 'Order 2209, one split leg, refund requested. I am passing you over now.'],
      ['S', 'No answer after 25 seconds'],
      ['A', 'The team did not pick up. I have asked them to call you back, and they will have these details.'],
    ],
  },
  hold: {
    topic: 'Waited for an engineer', outcome: 'handed_off',
    lines: [
      HOLD_HI,
      ['C', 'I will wait, but is there a known outage right now?'],
      ['A', 'I do not have confirmed information about outages, so I would rather not guess. I can note the question for the engineer.'],
      ['C', 'Sure. The dashboard has been blank since about eight.'],
      ['A', 'Noted: dashboard blank since about eight. You are next in line.'],
      ['C', 'Okay.'],
      ['S', 'An engineer is available'],
      ['A', 'An engineer is free now. They have your note about the dashboard. Connecting you.'],
      ['S', 'Transferred to support desk'],
    ],
  },
  callback: {
    topic: 'Asked for a callback', outcome: 'resolved',
    lines: [
      HOLD_HI,
      ['C', 'I cannot wait. Can someone call me back?'],
      ['A', 'Would this morning, this afternoon or tomorrow work better?'],
      ['C', 'This afternoon.'],
      ['A', 'Just to check: a callback this afternoon, on the number you are calling from. Is that right?'],
      ['C', 'Yes.'],
      ['T', 'request_callback', { window: 'this afternoon' }, 'ok', 'Callback requested for this afternoon', 'callback-r1'],
      ['A', 'Done. Your callback is requested for this afternoon.', 'request_callback'],
    ],
  },
  dropped: {
    topic: 'Hung up before finishing', outcome: 'caller_left',
    lines: [
      ORDER_HI,
      ['C', 'Hello? Is this a real person?'],
      ['A', 'I am an automated assistant for Parcel and Pine. I can look up an order, or pass you to a person.'],
      ['S', 'Caller hung up'],
    ],
  },
};

export const isLive = (c: Call, now: number) => now < c.startedAt + c.duration;

/** Events the platform would have seen by now. */
export const visibleEvents = (c: Call, now: number) => c.events.filter((e) => c.startedAt + e.t <= now);

export const OUTCOME_LABEL: Record<CallOutcome, string> = {
  resolved: 'Resolved',
  handed_off: 'Handed off',
  message_taken: 'Message taken',
  caller_left: 'Caller left',
};

export const total = (l: { endpoint: number; model: number; tool: number; speech: number }) => l.endpoint + l.model + l.tool + l.speech;

export function callLatencies(c: Call): number[] {
  return c.events.flatMap((e) => (e.kind === 'agent' && e.latency ? [total(e.latency)] : []));
}

export const median = (xs: number[]) => {
  if (!xs.length) return 0;
  const s = [...xs].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 ? s[m] : Math.round((s[m - 1] + s[m]) / 2);
};

import { authorize, type GatewayResult } from './gateway';
import { fill, REGISTRY, toolById } from './registry';
import type { AgentSpec, ToolDef } from './types';

/**
 * Rule-based stand-in for the conversation engine. It is deterministic so the
 * release gate can replay it, and every action still goes through authorize().
 */
export interface Pending {
  toolId: string;
  args: Record<string, string>;
  stage: 'collect' | 'verify' | 'confirm';
  asking?: string;
  revision: number;
}

export interface Decision {
  toolId: string;
  args: Record<string, string>;
  result: GatewayResult;
}

export interface Session {
  revision: number;
  receipts: Map<string, string>;
  pending?: Pending;
  last?: { toolId: string; args: Record<string, string>; key: string };
  verified: boolean;
  misses: number;
  offeredHandoff: boolean;
  actions: number;
  ended: boolean;
}

export interface Reply {
  session: Session;
  text: string;
  source?: string;
  decisions: Decision[];
  handoff?: string;
}

export const newSession = (): Session => ({ revision: 1, receipts: new Map(), verified: false, misses: 0, offeredHandoff: false, actions: 0, ended: false });

const STOP = new Set('a an and are at be can could do does for from have how i if in is it me my need of on or our please the there this to want we what when where which who will with would you your get about long much'.split(' '));
const words = (s: string): string[] => s.toLowerCase().match(/[a-z0-9']+/g) ?? [];
const stem = (w: string) => w.slice(0, 5);
const tokens = (s: string) => new Set(words(s).filter((w) => !STOP.has(w) && w.length > 2).map(stem));

const has = (text: string, phrase: string) => {
  const p = phrase.trim().toLowerCase();
  return p.length > 0 && new RegExp(`(^|[^a-z0-9])${p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}`, 'i').test(text);
};

const HUMAN = ['human', 'real person', 'a person', 'someone', 'representative', 'speak to', 'talk to', 'transfer me', 'operator', 'manager'];
const URGENT = ['emergency', 'urgent', 'chest pain', "can't breathe", 'cannot breathe', 'gas leak', 'fire', 'flooding', 'bleeding'];
const isYes = (t: string) => /^\s*(yes|yeah|yep|yup|sure|correct|confirm|go ahead|please do|that's right|ok|okay)\b/i.test(t);
const isNo = (t: string) => /^\s*(no|nope|don't|do not|cancel|stop|never mind|nevermind)\b/i.test(t);

function pickOption(text: string, options: string[]): string | undefined {
  const t = text.toLowerCase();
  const exact = options.find((o) => t.includes(o.toLowerCase()));
  if (exact) return exact;
  const said = new Set(words(text));
  const hits = options.filter((o) => words(o).some((w) => w.length > 3 && said.has(w) && options.filter((x) => words(x).includes(w)).length === 1));
  return hits.length === 1 ? hits[0] : undefined;
}

function findFact(spec: AgentSpec, text: string) {
  const said = tokens(text);
  const pool = [
    ...spec.facts.map((f) => ({ topic: f.topic, value: f.value as string | null, source: f.source })),
    ...spec.questions.map((q) => ({ topic: q.topic, value: q.resolution?.kind === 'answer' ? q.resolution.value : null, source: 'Owner answer' })),
  ];
  let best: { topic: string; value: string | null; source: string; score: number } | undefined;
  for (const f of pool) {
    let score = 0;
    for (const w of tokens(f.topic)) if (said.has(w)) score += 2;
    if (f.value) for (const w of tokens(f.value)) if (said.has(w)) score += 1;
    if (/hour|open|close/i.test(f.topic) && /\b(open|close|closing|hours)\b/i.test(text)) score += 2;
    if (/address|location|find/i.test(f.topic) && /\b(where|address|located|directions)\b/i.test(text)) score += 2;
    if (/price|fee|cost/i.test(f.topic) && /\b(price|cost|charge|fee|how much)\b/i.test(text)) score += 2;
    if (score > (best?.score ?? 1)) best = { ...f, score };
  }
  return best;
}

const sentence = (s: string) => {
  const t = s.trim();
  return t.charAt(0).toUpperCase() + t.slice(1) + (/[.!?]$/.test(t) ? '' : '.');
};

function matchTool(spec: AgentSpec, text: string): ToolDef | undefined {
  const scored = REGISTRY.map((t) => ({ t, score: Math.max(0, ...t.intents.filter((i) => has(text, i)).map((i) => i.length + (spec.grants.some((g) => g.toolId === t.id) ? 20 : 0))) })).filter((x) => x.score > 0);
  return scored.sort((a, b) => b.score - a.score)[0]?.t;
}

export function respond(spec: AgentSpec, prev: Session, text: string, opts: { fault?: 'timeout'; /** The caller spoke over the last reply before hearing it. */ unheard?: boolean } = {}): Reply {
  const s: Session = structuredClone(prev);
  const decisions: Decision[] = [];
  const reply = (t: string, extra: Partial<Reply> = {}): Reply => ({ session: s, text: t, decisions, ...extra });

  const run = (toolId: string, args: Record<string, string>, confirmed: boolean, revision = s.revision, key = `${toolId}-r${s.revision}-${s.actions}`) => {
    const result = authorize(spec, { toolId, args, confirmed, verified: s.verified, key, revision, currentRevision: s.revision, fault: opts.fault }, s.receipts);
    decisions.push({ toolId, args, result });
    return { result, key };
  };
  const toPerson = (reason: string, lead = '') => {
    s.ended = true;
    s.pending = undefined;
    const fallback = spec.handoff.noAnswer === 'callback' ? ' If nobody picks up, I will arrange a callback.' : spec.handoff.noAnswer === 'message' ? ' If nobody picks up, I will take a message.' : '';
    return reply(`${lead}I am passing you to ${spec.handoff.destination || 'a colleague'} with a summary of this call.${fallback}`, { handoff: reason });
  };
  const offer = (t: string) => {
    s.offeredHandoff = true;
    return reply(`${t} Would you like me to pass you to a person?`);
  };

  /** Moves a tool request forward: collect, verify, confirm, execute. */
  const advance = (p: Pending): Reply => {
    const tool = toolById(p.toolId)!;
    const grant = spec.grants.find((g) => g.toolId === p.toolId);
    if (!grant) {
      const args = Object.fromEntries(tool.args.map((a) => [a.id, p.args[a.id] ?? a.options?.[0] ?? a.example ?? '']));
      run(p.toolId, args, false);
      s.pending = undefined;
      return offer('That is not something I am able to do on this line.');
    }
    const need = tool.args.find((a) => !p.args[a.id]);
    if (need) {
      s.pending = { ...p, stage: 'collect', asking: need.id };
      return reply(need.ask);
    }
    if (grant.verify && !s.verified) {
      s.pending = { ...p, stage: 'verify' };
      return reply('Before I open that record, what is the postcode on it?');
    }
    if (grant.confirm && p.stage !== 'confirm') {
      run(p.toolId, p.args, false, p.revision);
      s.pending = { ...p, stage: 'confirm' };
      return reply(`Just to check: ${fill(tool.readback ?? tool.name.toLowerCase(), p.args)}. Is that right?`);
    }
    const { result, key } = run(p.toolId, p.args, p.stage === 'confirm', p.revision);
    s.pending = undefined;
    if (result.outcome === 'timeout') {
      if (spec.onToolFailure === 'none') return reply(`${fill(tool.result, p.args)}.`);
      if (spec.onToolFailure === 'offer_handoff') return offer('I did not get an answer from that system, so nothing is confirmed.');
      return reply('I did not get an answer from that system, so nothing is confirmed yet. Shall I try again?');
    }
    if (result.outcome !== 'ok') return offer('I was not able to do that.');
    s.last = { toolId: p.toolId, args: p.args, key };
    s.actions += 1;
    return reply(tool.effect === 'read' ? `${sentence(result.detail)}` : `Done. ${sentence(result.detail)}`, { source: tool.id });
  };

  // 1. People and safety come before everything else.
  if (URGENT.some((k) => has(text, k)) && spec.handoff.triggers.includes('urgent')) return toPerson('Urgent request', 'This sounds urgent. If anyone is in danger, hang up and call your local emergency number. ');
  if (s.offeredHandoff && isYes(text)) return toPerson('Caller accepted a transfer');
  if (HUMAN.some((k) => has(text, k))) {
    if (spec.handoff.triggers.includes('caller_asks')) return toPerson('Caller asked for a person');
    return reply('I am not able to transfer this call.');
  }
  s.offeredHandoff = false;
  const boundary = spec.boundaries.find((b) => b.keywords.some((k) => has(text, k)));
  if (boundary) {
    s.pending = undefined;
    return offer(`I cannot help with ${boundary.label.charAt(0).toLowerCase() + boundary.label.slice(1)}.`);
  }

  // 2. A request already in progress.
  const p = s.pending;
  if (p) {
    const tool = toolById(p.toolId)!;
    if (p.stage === 'confirm') {
      const choice = tool.args.find((a) => a.type === 'choice');
      const changed = choice && pickOption(text, choice.options!);
      if (choice && changed && changed !== p.args[choice.id]) {
        s.revision += 1;
        run(p.toolId, p.args, true, p.revision);
        return advance({ ...p, args: { ...p.args, [choice.id]: changed }, stage: 'collect', revision: s.revision });
      }
      // A yes to a readback the caller never heard is not a confirmation.
      if (isYes(text) && opts.unheard) return reply(`Sorry, let me finish so you know what you are agreeing to: ${fill(tool.readback ?? tool.name.toLowerCase(), p.args)}. Is that right?`);
      if (isYes(text)) return advance(p);
      if (isNo(text)) {
        s.revision += 1;
        run(p.toolId, p.args, true, p.revision);
        s.pending = undefined;
        return reply('No problem, I have dropped that. Nothing was changed. What would you like instead?');
      }
      return reply(`I still need a yes or no before I ${fill(tool.readback ?? tool.name.toLowerCase(), p.args)}.`);
    }
    if (isNo(text)) {
      s.pending = undefined;
      return reply('No problem. What else can I help with?');
    }
    if (p.stage === 'verify') {
      if (/[a-z0-9]{3,}/i.test(text)) {
        s.verified = true;
        return advance({ ...p, stage: 'collect' });
      }
      return reply('I did not catch that. What is the postcode?');
    }
    const arg = tool.args.find((a) => a.id === p.asking)!;
    const value = arg.type === 'choice' ? pickOption(text, arg.options!) : arg.type === 'reference' ? text.match(new RegExp(arg.pattern!))?.[0] : text.trim();
    if (value) return advance({ ...p, args: { ...p.args, [arg.id]: value } });
    const aside = findFact(spec, text);
    if (aside?.value) return reply(`${sentence(aside.value)} ${arg.ask}`, { source: aside.source });
    return reply(`Sorry, I did not catch that. ${arg.ask}`);
  }

  // 3. A repeated yes must never repeat the action.
  if (s.last && isYes(text) && toolById(s.last.toolId)?.effect === 'write') {
    const { result } = run(s.last.toolId, s.last.args, true, s.revision, s.last.key);
    if (result.outcome === 'duplicate') return reply(`That is already done. ${sentence(s.receipts.get(s.last.key)!)} Anything else?`);
  }
  if (isNo(text)) return reply('All right. Thanks for calling, goodbye.');

  // 4. A new question or request.
  const tool = matchTool(spec, text);
  const fact = findFact(spec, text);
  const asking = /\?|^\s*(what|when|how|do|does|are|is|where|which|can you tell)\b/i.test(text);
  const wantsAction = /\b(book|track|open a ticket|reserve|look up|call me back|check my|check on|report)\b/i.test(text);
  // A reference number means the caller wants that record, not general information.
  const hasReference = !!tool?.args.some((a) => a.type === 'reference' && new RegExp(a.pattern!).test(text));
  if (fact && !hasReference && (!tool || (asking && !wantsAction && fact.score >= 2))) {
    s.misses = 0;
    if (fact.value) return reply(sentence(fact.value), { source: fact.source });
    return offer(`I do not have confirmed information about ${fact.topic.toLowerCase()}, so I would rather not guess.`);
  }
  if (tool) {
    s.misses = 0;
    const args: Record<string, string> = {};
    for (const a of tool.args) {
      const v = a.type === 'choice' ? pickOption(text, a.options!) : a.type === 'reference' ? text.match(new RegExp(a.pattern!))?.[0] : undefined;
      if (v) args[a.id] = v;
    }
    return advance({ toolId: tool.id, args, stage: 'collect', revision: s.revision });
  }
  s.misses += 1;
  if (s.misses >= 2 && spec.handoff.triggers.includes('repeated_failure')) return toPerson('Two failed attempts', 'I am not getting this right. ');
  if (/^\s*(hi|hello|hey|thanks|thank you)\b/i.test(text)) {
    s.misses = 0;
    return reply('Hello. What can I help with?');
  }
  return reply('I do not have an answer for that. Could you put it another way?');
}

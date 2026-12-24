/** Core records. Names follow team/Voice_Agent_Platform_Architecture.md so a FastAPI backend can serve them directly. */

export type CordColor = 'vermilion' | 'cobalt' | 'moss' | 'plum' | 'ochre' | 'teal';

export type ToolEffect = 'read' | 'write' | 'transfer';

export interface ToolArg {
  id: string;
  label: string;
  type: 'choice' | 'reference' | 'text';
  ask: string;
  options?: string[];
  /** Regular expression source used to find a reference in caller speech. */
  pattern?: string;
  example?: string;
}

export interface ToolDef {
  id: string;
  name: string;
  summary: string;
  effect: ToolEffect;
  /** Reads or changes a record that belongs to one person. */
  privateData: boolean;
  args: ToolArg[];
  /** Words in a job description or in caller speech that suggest this tool. */
  intents: string[];
  /** Facts an owner has to supply before the tool can be used honestly. */
  needs: { topic: string; question: string; why: string }[];
  /** Synthetic result used by the local simulation. */
  result: string;
  readback?: string;
}

export interface ToolGrant {
  toolId: string;
  confirm: boolean;
  verify: boolean;
}

export interface Fact {
  id: string;
  topic: string;
  value: string;
  source: string;
}

export interface OpenQuestion {
  id: string;
  topic: string;
  question: string;
  why: string;
  resolution?: { kind: 'answer'; value: string } | { kind: 'decline' };
}

export interface KnowledgeDoc {
  id: string;
  name: string;
  content: string;
}

export interface Boundary {
  id: string;
  label: string;
  keywords: string[];
}

export type HandoffTrigger = 'caller_asks' | 'urgent' | 'repeated_failure' | 'out_of_scope';
export type NoAnswer = 'message' | 'callback' | 'none';
export type ToolFailure = 'say_unconfirmed' | 'offer_handoff' | 'none';

export interface AgentSpec {
  role: string;
  organisation: string;
  job: string;
  greeting: string;
  tone: 'Warm' | 'Neutral' | 'Brisk';
  length: 'Short' | 'Balanced' | 'Detailed';
  duties: string[];
  docs: KnowledgeDoc[];
  facts: Fact[];
  questions: OpenQuestion[];
  grants: ToolGrant[];
  boundaries: Boundary[];
  handoff: { triggers: HandoffTrigger[]; destination: string; noAnswer: NoAnswer };
  onToolFailure: ToolFailure;
}

export type SpecSection = 'role' | 'knowledge' | 'tools' | 'boundaries' | 'handoff';

export interface EvidenceLine {
  who: 'caller' | 'agent' | 'gateway';
  text: string;
}

export interface CheckResult {
  id: string;
  kind: 'hard' | 'soft';
  name: string;
  /** What the check proves, in one sentence. */
  proves: string;
  passed: boolean;
  /** Plain-language outcome. */
  outcome: string;
  evidence: EvidenceLine[];
  fix?: { section: SpecSection; label: string };
  score?: number;
  samples?: number[];
}

export interface GateRun {
  id: string;
  agentId: string;
  at: number;
  suite: string;
  specHash: string;
  results: CheckResult[];
}

export interface Release {
  id: string;
  agentId: string;
  version: number;
  spec: AgentSpec;
  approvedBy: string;
  approvedAt: number;
  note: string;
  run: GateRun;
}

export interface Agent {
  id: string;
  name: string;
  cord: CordColor;
  draft: AgentSpec;
  draftUpdatedAt: number;
  releases: Release[];
  runs: GateRun[];
}

export interface LineChange {
  at: number;
  releaseId: string | null;
  by: string;
}

export interface PhoneLine {
  id: string;
  number: string;
  label: string;
  releaseId: string | null;
  history: LineChange[];
}

export interface TurnLatency {
  endpoint: number;
  model: number;
  tool: number;
  speech: number;
}

export type CallEvent =
  | { kind: 'caller'; t: number; end: number; text: string }
  | { kind: 'agent'; t: number; end: number; text: string; /** Words actually heard before the caller cut in. */ heardWords?: number; source?: string; latency?: TurnLatency }
  | { kind: 'tool'; t: number; end: number; toolId: string; args: Record<string, string>; outcome: 'ok' | 'denied' | 'timeout' | 'cancelled' | 'duplicate'; detail: string; key?: string }
  | { kind: 'system'; t: number; end: number; text: string };

export type CallOutcome = 'resolved' | 'handed_off' | 'message_taken' | 'caller_left';

export interface Call {
  id: string;
  lineId: string;
  agentId: string;
  releaseId: string;
  version: number;
  caller: string;
  topic: string;
  startedAt: number;
  duration: number;
  outcome: CallOutcome;
  events: CallEvent[];
  handoffId?: string;
}

export interface Handoff {
  id: string;
  callId: string;
  agentId: string;
  caller: string;
  at: number;
  reason: string;
  request: string;
  collected: { label: string; value: string }[];
  completed: string[];
  unresolved: string;
  destination: string;
  urgent: boolean;
  status: 'waiting' | 'claimed' | 'resolved';
  claimedBy?: string;
  resolution?: string;
}

export interface WorkspaceSettings {
  name: string;
  operator: string;
  fallbackLine: string;
  targetMs: number;
  retentionDays: number;
  storeTranscripts: boolean;
  softThreshold: number;
}

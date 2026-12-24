import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { perform, SCRIPTS } from '@/domain/calls';
import { draftSpec, type DraftInput } from '@/domain/drafting';
import { runGate, summarise } from '@/domain/gate';
import { emptyWorkspace, seed, type SeedData } from '@/domain/seed';
import { diffSpecs, specHash } from '@/domain/spec';
import type { Agent, AgentSpec, Call, CordColor, GateRun, PhoneLine, Release, WorkspaceSettings } from '@/domain/types';

const CORDS: CordColor[] = ['plum', 'teal', 'vermilion', 'cobalt', 'moss', 'ochre'];

interface Actions {
  createAgent(input: DraftInput): string;
  renameAgent(id: string, name: string): void;
  deleteAgent(id: string): void;
  updateDraft(id: string, change: (spec: AgentSpec) => void): void;
  discardDraft(id: string): void;
  restoreToDraft(releaseId: string): void;
  recordRun(id: string): GateRun;
  approve(id: string, note: string): Release | null;
  patch(lineId: string, releaseId: string | null): void;
  renameLine(lineId: string, label: string): void;
  simulateCall(lineId: string): string | null;
  claim(id: string): void;
  resolve(id: string, note: string): void;
  reopen(id: string): void;
  saveSettings(s: Partial<WorkspaceSettings>): void;
  resetDemo(): void;
  clearAll(): void;
}

export type State = SeedData & Actions;

/**
 * All reads and writes go through this store. To connect the FastAPI backend,
 * replace the bodies of these actions with requests; screens do not change.
 */
export const useStore = create<State>()(
  persist(
    (set, get) => {
      const editAgent = (id: string, f: (a: Agent) => Agent) => set((s) => ({ agents: s.agents.map((a) => (a.id === id ? f(a) : a)) }));
      return {
        ...seed(),

        createAgent(input) {
          const s = get();
          const base = input.name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '') || 'agent';
          let id = base;
          for (let i = 2; s.agents.some((a) => a.id === id); i++) id = `${base}_${i}`;
          const used = s.agents.map((a) => a.cord);
          const cord = CORDS.find((c) => !used.includes(c)) ?? CORDS[s.agents.length % CORDS.length];
          set({ agents: [...s.agents, { id, name: input.name.trim(), cord, draft: draftSpec(input), draftUpdatedAt: Date.now(), releases: [], runs: [] }] });
          return id;
        },
        renameAgent: (id, name) => editAgent(id, (a) => ({ ...a, name })),
        deleteAgent: (id) => set((s) => ({ agents: s.agents.filter((a) => a.id !== id) })),
        updateDraft: (id, change) =>
          editAgent(id, (a) => {
            const draft = structuredClone(a.draft);
            change(draft);
            return { ...a, draft, draftUpdatedAt: Date.now() };
          }),
        discardDraft: (id) => editAgent(id, (a) => (a.releases[0] ? { ...a, draft: structuredClone(a.releases[0].spec), draftUpdatedAt: Date.now(), runs: [a.releases[0].run, ...a.runs.filter((r) => r.id !== a.releases[0].run.id)] } : a)),
        restoreToDraft(releaseId) {
          const r = findRelease(get().agents, releaseId);
          if (r) editAgent(r.agentId, (a) => ({ ...a, draft: structuredClone(r.spec), draftUpdatedAt: Date.now() }));
        },
        recordRun(id) {
          const a = get().agents.find((x) => x.id === id)!;
          const run = runGate(id, a.draft, get().settings.softThreshold);
          editAgent(id, (x) => ({ ...x, runs: [run, ...x.runs].slice(0, 20) }));
          return run;
        },
        approve(id, note) {
          const a = get().agents.find((x) => x.id === id);
          const run = a?.runs[0];
          // The interface hides this path, but the rule belongs here: no passing run for this exact draft, no release.
          if (!a || !run || run.specHash !== specHash(a.draft) || summarise(run).blocked) return null;
          const version = (a.releases[0]?.version ?? 0) + 1;
          const release: Release = { id: `${id}_v${version}`, agentId: id, version, spec: structuredClone(a.draft), approvedBy: get().settings.operator, approvedAt: Date.now(), note: note.trim() || (version === 1 ? 'First release' : 'No note'), run };
          editAgent(id, (x) => ({ ...x, releases: [release, ...x.releases] }));
          return release;
        },
        patch: (lineId, releaseId) =>
          set((s) => ({ lines: s.lines.map((l) => (l.id === lineId && l.releaseId !== releaseId ? { ...l, releaseId, history: [{ at: Date.now(), releaseId, by: s.settings.operator }, ...l.history] } : l)) })),
        renameLine: (lineId, label) => set((s) => ({ lines: s.lines.map((l) => (l.id === lineId ? { ...l, label } : l)) })),
        simulateCall(lineId) {
          const s = get();
          const line = s.lines.find((l) => l.id === lineId);
          const release = line?.releaseId ? findRelease(s.agents, line.releaseId) : undefined;
          if (!line || !release) return null;
          const call = makeCall(line, release, s.calls);
          set({ calls: [call, ...s.calls] });
          return call.id;
        },
        claim: (id) => set((s) => ({ handoffs: s.handoffs.map((h) => (h.id === id ? { ...h, status: 'claimed', claimedBy: s.settings.operator } : h)) })),
        resolve: (id, note) => set((s) => ({ handoffs: s.handoffs.map((h) => (h.id === id ? { ...h, status: 'resolved', resolution: note, claimedBy: h.claimedBy ?? s.settings.operator } : h)) })),
        reopen: (id) => set((s) => ({ handoffs: s.handoffs.map((h) => (h.id === id ? { ...h, status: 'claimed', resolution: undefined } : h)) })),
        saveSettings: (x) =>
          set((s) => {
            const settings = { ...s.settings, ...x };
            const cutoff = Date.now() - settings.retentionDays * 86_400_000;
            return { settings, calls: s.calls.filter((c) => c.startedAt >= cutoff) };
          }),
        resetDemo: () => set({ ...seed() }),
        clearAll: () => set((s) => ({ ...emptyWorkspace(), settings: s.settings })),
      };
    },
    { name: 'switchboard-workspace', version: 1 },
  ),
);

export const findRelease = (agents: Agent[], id: string | null | undefined): Release | undefined => (id ? agents.flatMap((a) => a.releases).find((r) => r.id === id) : undefined);

export type DraftState = 'incomplete' | 'untested' | 'blocked' | 'ready' | 'released';

/** Where a draft stands on its way to a release. */
export function draftState(a: Agent): DraftState {
  const latest = a.releases[0];
  if (latest && diffSpecs(latest.spec, a.draft).length === 0) return 'released';
  const run = a.runs[0];
  if (run && run.specHash === specHash(a.draft)) return summarise(run).blocked ? 'blocked' : 'ready';
  return a.draft.questions.some((q) => !q.resolution) ? 'incomplete' : 'untested';
}

let counter = 0;
/** Builds a synthetic call that only uses what the release allows. */
function makeCall(line: PhoneLine, release: Release, existing: Call[]): Call {
  counter += 1;
  const { spec } = release;
  const known: Record<string, (keyof typeof SCRIPTS)[]> = { front_desk: ['correction', 'hours'], order_support: ['order', 'timeout'], hold_companion: ['callback'] };
  const own = known[release.agentId];
  const script = own
    ? SCRIPTS[own[existing.filter((c) => c.agentId === release.agentId).length % own.length]]
    : {
        topic: spec.facts[0] ? `Asked about ${spec.facts[0].topic.toLowerCase()}` : 'General question',
        outcome: 'resolved' as const,
        lines: [
          ['A', spec.greeting] as ['A', string],
          ...spec.facts.slice(0, 2).flatMap((f) => [['C', `Can you tell me about ${f.topic.toLowerCase()}?`] as ['C', string], ['A', f.value, f.source] as ['A', string, string]]),
          ['C', 'That is all I needed, thank you.'] as ['C', string],
          ['A', 'Thanks for calling. Goodbye.'] as ['A', string],
        ],
      };
  const { events, duration } = perform(script, existing.length + counter);
  return { id: `call_${1040 + existing.length + counter}`, lineId: line.id, agentId: release.agentId, releaseId: release.id, version: release.version, caller: `+1 415 555 01${String(10 + ((existing.length * 7 + counter) % 89))}`, topic: script.topic, startedAt: Date.now(), duration, outcome: script.outcome, events };
}

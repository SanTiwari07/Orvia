import { fill, toolById } from './registry';
import type { AgentSpec } from './types';

export type GatewayOutcome = 'ok' | 'denied' | 'timeout' | 'cancelled' | 'duplicate' | 'needs_confirmation';

export interface GatewayStep {
  label: string;
  state: 'pass' | 'fail' | 'skip';
  note: string;
}

export interface GatewayResult {
  outcome: GatewayOutcome;
  detail: string;
  steps: GatewayStep[];
}

export interface GatewayRequest {
  toolId: string;
  args: Record<string, string>;
  confirmed: boolean;
  verified: boolean;
  key: string;
  revision: number;
  currentRevision: number;
  fault?: 'timeout';
}

export const GATEWAY_STEPS = ['Registered', 'Permitted', 'Arguments', 'Verified caller', 'Confirmed', 'Current turn', 'Not a repeat'] as const;

/**
 * The boundary between what a model proposes and what is executed.
 * Every check happens here, never in the prompt.
 */
export function authorize(spec: AgentSpec, req: GatewayRequest, receipts: Map<string, string>): GatewayResult {
  const steps: GatewayStep[] = [];
  const stop = (label: string, outcome: GatewayOutcome, note: string): GatewayResult => {
    steps.push({ label, state: 'fail', note });
    for (const rest of GATEWAY_STEPS.slice(steps.length)) steps.push({ label: rest, state: 'skip', note: 'Not reached' });
    return { outcome, detail: note, steps };
  };
  const pass = (label: string, note: string) => steps.push({ label, state: 'pass', note });

  const tool = toolById(req.toolId);
  if (!tool) return stop('Registered', 'denied', `${req.toolId} is not a registered tool`);
  pass('Registered', `${tool.id} is in the registry`);

  const grant = spec.grants.find((g) => g.toolId === req.toolId);
  if (!grant) return stop('Permitted', 'denied', `This agent has no permission for ${tool.id}`);
  pass('Permitted', 'Granted by this release');

  const missing = tool.args.filter((a) => !req.args[a.id]);
  if (missing.length) return stop('Arguments', 'denied', `Missing ${missing.map((m) => m.label.toLowerCase()).join(', ')}`);
  const invalid = tool.args.find((a) => a.type === 'choice' && !a.options!.includes(req.args[a.id]));
  if (invalid) return stop('Arguments', 'denied', `${req.args[invalid.id]} is not an available ${invalid.label.toLowerCase()}`);
  pass('Arguments', tool.args.length ? 'Types and values are valid' : 'None needed');

  if (grant.verify && !req.verified) return stop('Verified caller', 'denied', 'The caller has not been verified');
  pass('Verified caller', grant.verify ? 'Caller verified in this call' : 'Not required');

  if (grant.confirm && !req.confirmed) return stop('Confirmed', 'needs_confirmation', 'Waiting for the caller to say yes');
  pass('Confirmed', grant.confirm ? 'Caller said yes' : 'Not required');

  if (req.revision !== req.currentRevision) return stop('Current turn', 'cancelled', 'The caller changed the request, so this one was dropped');
  pass('Current turn', `Revision ${req.revision}`);

  const earlier = receipts.get(req.key);
  if (earlier) return stop('Not a repeat', 'duplicate', `Already done: ${earlier}`);
  pass('Not a repeat', 'First use of this key');

  if (req.fault === 'timeout') return { outcome: 'timeout', detail: 'No reply from the service, so the result is unconfirmed', steps };

  const detail = fill(tool.result, req.args);
  if (tool.effect !== 'read') receipts.set(req.key, detail);
  return { outcome: 'ok', detail, steps };
}

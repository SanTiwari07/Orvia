import { useEffect, useState, type ReactNode } from 'react';
import { useNavigate } from 'react-router';
import { toast } from 'sonner';
import { useStore } from '@/app/store';
import { useTheme, type Theme } from '@/app/theme';
import type { WorkspaceSettings } from '@/domain/types';
import { Button, Field, Modal, PageHeader, Pick, Segmented, Status, Toggle } from '@/ui/kit';

const CONNECTIONS = [
  { name: 'Twilio Voice', what: 'Rings your numbers and carries the audio.', vars: ['TWILIO_ACCOUNT_SID', 'TWILIO_AUTH_TOKEN'] },
  { name: 'Conversation Relay', what: 'Turns speech into text and back during a call.', vars: ['RELAY_WSS_URL'] },
  { name: 'Language model', what: 'Understands callers and writes replies.', vars: ['MODEL_API_KEY'] },
];

export function Settings() {
  const { settings, saveSettings, resetDemo, clearAll } = useStore();
  const { theme, setTheme } = useTheme();
  const go = useNavigate();
  const [f, setF] = useState<WorkspaceSettings>(settings);
  const [ask, setAsk] = useState<'reset' | 'clear' | null>(null);
  useEffect(() => setF(settings), [settings]);
  const set = <K extends keyof WorkspaceSettings>(k: K, v: WorkspaceSettings[K]) => setF((x) => ({ ...x, [k]: v }));
  const errors = {
    name: f.name.trim() ? '' : 'The workspace needs a name.',
    fallbackLine: !f.fallbackLine.trim() || /^\+[\d\s().-]{8,20}$/.test(f.fallbackLine.trim()) ? '' : 'Use the full number, starting with + and the country code.',
    targetMs: f.targetMs >= 500 && f.targetMs <= 5000 ? '' : 'Choose between 0.5 and 5 seconds.',
  };
  const dirty = JSON.stringify(f) !== JSON.stringify(settings);
  const bad = Object.values(errors).some(Boolean);

  return (
    <>
      <PageHeader title="Settings" />
      <form className="max-w-3xl space-y-11" noValidate onSubmit={(e) => { e.preventDefault(); if (bad) return; saveSettings(f); toast.success('Settings saved'); }}>
        <Group title="Workspace">
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <Field label="Name" htmlFor="w-name" error={errors.name}><input id="w-name" className="input" value={f.name} aria-invalid={!!errors.name} onChange={(e) => set('name', e.target.value)} /></Field>
            <Field label="Your name" htmlFor="w-op" hint="Shown on approvals and handoffs."><input id="w-op" className="input" value={f.operator} onChange={(e) => set('operator', e.target.value)} /></Field>
          </div>
          <div><p className="mb-1.5 text-sm font-medium">Theme</p><Segmented<Theme> label="Theme" value={theme} onChange={setTheme} options={[{ value: 'system', label: 'Match system' }, { value: 'light', label: 'Light' }, { value: 'dark', label: 'Dark' }]} /></div>
        </Group>

        <Group title="Connections" lead="Keys are read from the server’s environment. They are never typed in or stored here.">
          <ul className="sheet-surface divide-y divide-line">
            {CONNECTIONS.map((c) => (
              <li key={c.name} className="grid grid-cols-1 gap-x-6 gap-y-1 px-4 py-3.5 sm:grid-cols-[minmax(0,1fr)_auto] sm:px-5">
                <div><p className="font-medium">{c.name}</p><p className="text-ink-2">{c.what}</p><p className="mt-1 flex flex-wrap gap-x-3 font-mono text-xs text-ink-3">{c.vars.map((v) => <span key={v}>{v}</span>)}</p></div>
                <Status tone="plain">Not connected</Status>
              </li>
            ))}
          </ul>
        </Group>

        <Group title="Calls" lead="Applies to every number.">
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <Field label="Fallback number" htmlFor="w-fb" error={errors.fallbackLine} hint="Rings if a number is disconnected or the platform is down."><input id="w-fb" type="tel" className="input num" value={f.fallbackLine} aria-invalid={!!errors.fallbackLine} onChange={(e) => set('fallbackLine', e.target.value)} /></Field>
            <Field label="Response target, in seconds" htmlFor="w-t" error={errors.targetMs} hint="From the caller finishing to the agent starting."><input id="w-t" type="number" step="0.1" min="0.5" max="5" className="input num" value={f.targetMs / 1000} aria-invalid={!!errors.targetMs} onChange={(e) => set('targetMs', Math.round(Number(e.target.value) * 1000))} /></Field>
          </div>
          <div className="flex items-center justify-between gap-6 border-y border-line py-3.5"><div><p className="font-medium">Keep transcripts</p><p className="text-ink-2">When off, only actions and outcomes are kept.</p></div><Toggle label="Keep transcripts" checked={f.storeTranscripts} onChange={(v) => set('storeTranscripts', v)} /></div>
          <Field label="Delete call records after" htmlFor="w-r" className="sm:max-w-64"><Pick id="w-r" label="Delete call records after" value={String(f.retentionDays)} onChange={(v) => set('retentionDays', Number(v))} options={[7, 30, 90].map((d) => ({ value: String(d), label: `${d} days` }))} /></Field>
        </Group>

        <Group title="Release gate" lead="Hard checks can’t be switched off. You can choose how strict the quality scores are.">
          <Field label={`Quality target: ${f.softThreshold} of 100`} htmlFor="w-s" hint="Scores below this are flagged before approval."><input id="w-s" type="range" min={50} max={95} step={5} value={f.softThreshold} onChange={(e) => set('softThreshold', Number(e.target.value))} className="h-8 w-full max-w-sm accent-[var(--primary)]" /></Field>
        </Group>

        <div className="flex items-center gap-3"><Button type="submit" variant="primary" disabled={!dirty || bad}>Save settings</Button>{dirty && <Button onClick={() => setF(settings)}>Undo changes</Button>}</div>

        <Group title="Demo data" lead="Everything in this workspace is synthetic and stored in this browser.">
          <div className="flex flex-wrap gap-2"><Button onClick={() => setAsk('reset')}>Restore demo data</Button><Button variant="danger" onClick={() => setAsk('clear')}>Start empty</Button></div>
        </Group>
      </form>
      <Modal open={!!ask} onOpenChange={(o) => !o && setAsk(null)} title={ask === 'reset' ? 'Restore demo data?' : 'Start with an empty workspace?'} description={ask === 'reset' ? 'Your agents, releases and calls are replaced by the original examples.' : 'All agents, releases, calls and handoffs in this browser are removed. You can restore the demo data later.'}
        footer={<><Button onClick={() => setAsk(null)}>Cancel</Button><Button variant="danger" onClick={() => { (ask === 'reset' ? resetDemo : clearAll)(); setAsk(null); toast(ask === 'reset' ? 'Demo data restored' : 'Workspace emptied'); go('/app'); }}>{ask === 'reset' ? 'Restore' : 'Empty workspace'}</Button></>} />
    </>
  );
}

function Group({ title, lead, children }: { title: string; lead?: string; children: ReactNode }) {
  return <section><h2 className="text-lg font-semibold">{title}</h2>{lead && <p className="max-w-[62ch] text-ink-2">{lead}</p>}<div className="mt-4 space-y-5">{children}</div></section>;
}

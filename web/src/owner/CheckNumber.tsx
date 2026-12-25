import { useEffect, useRef, useState } from 'react';
import { toast } from 'sonner';
import { api, type ApiError } from '@/api';
import { Button, Field, Working } from '@/ui/kit';
import type { Business } from './Settings';

/** We ring the person who takes over and read them a code, and the owner types it here. It sits inside the settings form, so it has no form of its own. */
export function CheckNumber({ phone, name, checked }: { phone: string; name: string; checked: (b: Business) => void }) {
  const [called, setCalled] = useState(false);
  const [busy, setBusy] = useState<'call' | 'code'>();
  const [error, setError] = useState('');
  const box = useRef<HTMLInputElement>(null);
  useEffect(() => { if (called) box.current?.focus(); }, [called]);

  async function run(what: 'call' | 'code', doIt: () => Promise<void>) {
    if (busy) return;
    setBusy(what);
    setError('');
    try { await doIt(); } catch (e) { setError((e as ApiError).message); if (what === 'code') box.current?.select(); }
    setBusy(undefined);
  }
  const call = () => run('call', async () => { await api('owner', '/business/verify', { method: 'POST', body: { agree: true } }); setCalled(true); });
  const check = () => run('code', async () => { const b = await api<Business>('owner', '/business/verify/code', { method: 'POST', body: { code: box.current!.value } }); toast.success('Number checked'); checked(b); });

  if (!called) {
    return (
      <>
        <p className="text-sm text-ink-2">Until this number is checked, agents take a message instead of passing calls to it. We’ll ring {phone} now and read out a code. Ask {name} for it, then type it here.</p>
        <Button className="mt-1.5" aria-disabled={busy === 'call'} onClick={call}><Working busy={busy === 'call'} doing="Calling…">Call with a code</Working></Button>
        {error && <p role="alert" className="text-sm text-bad">{error}</p>}
      </>
    );
  }
  return (
    <div className="mt-1 w-full">
      <p role="status" className="mb-3 text-sm text-ink-2">We’re calling {phone}. The code works for ten minutes.</p>
      <Field label="Code from the call" htmlFor="phone_code" error={error}>
        <input ref={box} id="phone_code" className="input tabular-nums" inputMode="numeric" autoComplete="one-time-code" maxLength={12} aria-invalid={!!error} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); void check(); } }} />
      </Field>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button aria-disabled={busy === 'code'} onClick={check}><Working busy={busy === 'code'} doing="Checking…">Check code</Working></Button>
        <Button variant="quiet" aria-disabled={busy === 'call'} onClick={call}>Call again</Button>
      </div>
    </div>
  );
}

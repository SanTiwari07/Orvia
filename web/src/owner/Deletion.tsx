import { useRef, useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router';
import { toast } from 'sonner';
import { api, type ApiError } from '@/api';
import { Button, Field, Modal, Working } from '@/ui/kit';
import { count } from '@/ui/when';
import { Group } from './Group';

interface Kept { calls: number; coming_appointments: number; orders: number; mentions: number }

export function DeleteCaller() {
  const input = useRef<HTMLInputElement>(null);
  const [kept, setKept] = useState<Kept>();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<{ error?: string; none?: boolean }>({});

  async function go(what: 'find' | 'delete') {
    if (busy) return;
    setBusy(true);
    setNote({});
    try {
      const found = await api<Kept>('owner', `/callers/${what}`, { method: 'POST', body: { phone: input.current!.value } });
      if (what === 'delete') { setOpen(false); toast.success('Deleted. Nothing is kept about this number.'); } else if (Object.values(found).some(Boolean)) { setKept(found); setOpen(true); } else setNote({ none: true });
    } catch (e) {
      if (what === 'delete') toast.error((e as ApiError).message); else { setNote({ error: (e as ApiError).message }); input.current?.focus(); }
    }
    setBusy(false);
  }
  const lines = kept && [
    kept.calls && `${count(kept.calls, 'call')}, with the conversation and any messages`,
    kept.coming_appointments && `${count(kept.coming_appointments, 'coming appointment')}, which will be cancelled`,
    kept.orders && count(kept.orders, 'order'),
    kept.mentions && `${count(kept.mentions, 'other conversation')} where someone said this number`,
  ].filter(Boolean);

  return (
    <Group title="Delete a caller" text="For when someone asks you to remove their details. You see what is kept before anything is deleted.">
      <form onSubmit={(e: FormEvent) => { e.preventDefault(); void go('find'); }} noValidate>
        <Field label="Caller’s phone number" htmlFor="caller" error={note.error} hint={note.none ? <span role="status" className="text-ink">Nothing is kept about this number.</span> : 'Calls that hid their number can’t be found this way.'}>
          <div className="flex gap-2"><input ref={input} id="caller" type="tel" inputMode="tel" autoComplete="off" maxLength={40} aria-invalid={!!note.error} onChange={() => setNote({})} className="input" /><Button type="submit" className="h-11!" aria-disabled={busy}>Find</Button></div>
        </Field>
      </form>
      <Modal open={open} onOpenChange={setOpen} title="Delete everything about this caller?" description="This can’t be undone. Encrypted backups keep it for up to 14 days."
        footer={<><Button onClick={() => setOpen(false)}>Cancel</Button><Button variant="danger" aria-disabled={busy} onClick={() => go('delete')}>Delete everything</Button></>}>
        <ul className="list-disc space-y-1 pl-5">{lines?.map((l) => <li key={String(l)}>{l}</li>)}</ul>
      </Modal>
    </Group>
  );
}

export function DeleteAccount({ name }: { name: string }) {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const box = e.currentTarget.elements.namedItem('password') as HTMLInputElement;
    if (!box.value) { setError('Enter the password you sign in with.'); return box.focus(); }
    setBusy(true);
    setError('');
    try {
      await api('owner', '/account/delete', { method: 'POST', body: { password: box.value } });
      navigate('/sign-in', { replace: true, state: { deleted: true } });
    } catch (e) {
      setError((e as ApiError).message);
      box.select();
      setBusy(false);
    }
  }
  return (
    <Group title="Delete this account" text="Removes your business, its agents, calls, bookings and messages. Your phone numbers stop.">
      <Button className="justify-self-start text-bad" onClick={() => { setError(''); setOpen(true); }}>Delete account</Button>
      <Modal open={open} onOpenChange={setOpen} title={`Delete ${name}?`} description="Everything goes at once, and this can’t be undone. Encrypted backups keep it for up to 14 days."
        footer={<><Button onClick={() => setOpen(false)}>Cancel</Button><Button type="submit" form="delete" variant="danger" aria-disabled={busy}><Working busy={busy} doing="Deleting…">Delete {name}</Working></Button></>}>
        <form id="delete" onSubmit={submit} noValidate>
          <Field label="Your password" htmlFor="own-password" error={error}><input id="own-password" name="password" type="password" autoComplete="current-password" autoFocus aria-invalid={!!error} className="input" /></Field>
        </form>
      </Modal>
    </Group>
  );
}

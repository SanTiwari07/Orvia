import { useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import { useNavigate } from 'react-router';
import { toast } from 'sonner';
import { api, signInPath, useLoad, type ApiError } from '@/api';
import { brand } from '@/brand';
import { LoadError } from '@/ui/Shell';
import { Button, Field, PageHeader, Pick, Status, Working } from '@/ui/kit';
import { Arrive } from '@/ui/motion';
import { DeleteAccount, DeleteCaller } from './Deletion';
import { CheckNumber } from './CheckNumber';
import { Group } from './Group';
import { OwnerShell } from './OwnerShell';

export interface Business { name: string; wanted_name: string; name_refused: string; timezone: string; contact_name: string; contact_phone: string; contact_verified: boolean; is_demo: boolean; status: 'pending' | 'approved'; can_check: boolean }

const ZONES = [
  ['Asia/Kolkata', 'India (IST)'], ['Asia/Dubai', 'Dubai'], ['Asia/Singapore', 'Singapore'], ['Australia/Sydney', 'Sydney'], ['Europe/London', 'London'], ['Europe/Berlin', 'Berlin and Paris'],
  ['America/New_York', 'US Eastern'], ['America/Chicago', 'US Central'], ['America/Denver', 'US Mountain'], ['America/Los_Angeles', 'US Pacific'],
];

function SettingsForm({ start, now, saved }: { start: Business; now: Business; saved: (b: Business) => void }) {
  const navigate = useNavigate();
  const form = useRef<HTMLFormElement>(null);
  const [zone, setZone] = useState(start.timezone);
  const [name, setName] = useState(start.wanted_name || start.name);
  const [busy, setBusy] = useState(false);
  const [wrong, setWrong] = useState<Record<string, string>>({});
  const zones = ZONES.some(([z]) => z === start.timezone) ? ZONES : [[start.timezone, start.timezone.replaceAll('_', ' ')], ...ZONES];
  const text = (id: 'name' | 'contact_name' | 'contact_phone') => ({ id, name: id, className: 'input', defaultValue: id === 'name' ? start.wanted_name || start.name : start[id], readOnly: start.is_demo, 'aria-invalid': !!wrong[id], onChange: (e: ChangeEvent<HTMLInputElement>) => { if (id === 'name') setName(e.target.value); if (wrong[id]) setWrong({ ...wrong, [id]: '' }); } });
  const nameHint = start.is_demo ? undefined
    : now.wanted_name && name.trim() === now.wanted_name ? `Waiting for our team to approve this name. Until then, agents keep answering as ${now.name}.`
    : now.name_refused && name.trim() === now.name ? `We couldn’t approve the last name you asked for: ${now.name_refused}`
    : now.status === 'approved' && name.trim() !== now.name ? `Our team checks a new name first. Until then, agents keep answering as ${now.name}.`
    : 'Our team checks a new name before agents use it.';

  async function save(e: FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setWrong({});
    try {
      const b = await api<Business>('owner', '/business', { method: 'PUT', body: { ...Object.fromEntries(new FormData(form.current!)), timezone: zone } });
      form.current!.querySelector<HTMLInputElement>('#contact_phone')!.value = b.contact_phone; // shown the usual way
      saved(b);
      toast.success('Settings saved');
    } catch (e) {
      const problem = e as ApiError;
      if (problem.status === 401) return navigate(signInPath.owner, { replace: true });
      setWrong(problem.fields);
      const [first] = Object.keys(problem.fields);
      if (first) document.getElementById(first)?.focus(); else toast.error(problem.message);
    }
    setBusy(false);
  }

  return (
    <form ref={form} onSubmit={save} noValidate className="divide-y divide-line border-y border-line">
      <Group title="Your business" text="Agents say this name on calls, once our team has approved it.">
        <Field label="Business name" htmlFor="name" error={wrong.name} hint={nameHint && <span role="status" className={now.wanted_name || now.name_refused ? 'font-medium text-warn' : undefined}>{nameHint}</span>}><input {...text('name')} autoComplete="organization" maxLength={80} /></Field>
        <Field label="Time zone" htmlFor="timezone" error={wrong.timezone} hint="Bookings and daily totals follow this clock.">
          <Pick id="timezone" label="Time zone" value={zone} onChange={setZone} options={zones.map(([value, label]) => ({ value, label }))} />
        </Field>
      </Group>
      <Group title="Who takes over" text="When a caller needs a person, the agent puts them through to this number. If nobody picks up, it takes a message.">
        <Field label="Name" htmlFor="contact_name" error={wrong.contact_name}><input {...text('contact_name')} autoComplete="name" maxLength={80} /></Field>
        <Field label="Phone number" htmlFor="contact_phone" error={wrong.contact_phone} hint={start.is_demo ? undefined : 'Indian numbers work without +91. Leave both empty and agents only take messages.'}>
          <input {...text('contact_phone')} type="tel" autoComplete="tel" inputMode="tel" maxLength={40} />
        </Field>
        {now.contact_phone && (
          <div className="flex flex-col items-start gap-1.5">
            <Status tone={now.contact_verified ? 'good' : 'warn'}>{now.contact_verified ? 'Verified' : 'Not verified'}</Status>
            {!now.contact_verified && (now.can_check ? <CheckNumber key={now.contact_phone} phone={now.contact_phone} name={now.contact_name} checked={saved} />
              : <p className="text-sm text-ink-2">We can’t check this number yet. That needs a code read out by phone, which works once phone calls are connected{now.status === 'pending' && ' and your business is approved'}. Until then, agents take a message instead of passing calls to it.</p>)}
          </div>
        )}
      </Group>
      <div className="grid gap-x-16 py-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]"><Button type="submit" variant="primary" aria-disabled={busy} className="justify-self-start lg:col-start-2"><Working busy={busy} doing="Saving…">Save changes</Working></Button></div>
    </form>
  );
}

export default function Settings() {
  const { data, error, reload } = useLoad<Business>('owner', '/business');
  const [latest, setLatest] = useState<Business>();
  const now = latest ?? data;
  return (
    <OwnerShell name={now?.name}>
      <title>{`Settings, ${brand.name}`}</title>
      <PageHeader title="Settings" lead={now?.is_demo ? 'This is a demo account, so its name and phone numbers are fixed. Everything else works.' : now?.status === 'pending' ? 'Our team is checking your business. You can set everything up now, and agents can go live once it’s approved.' : undefined}>
        {now && <Status tone={now.is_demo ? 'plain' : now.status === 'pending' ? 'warn' : 'good'}>{now.is_demo ? 'Demo business' : now.status === 'pending' ? 'Waiting for approval' : 'Approved'}</Status>}
      </PageHeader>
      {error ? <LoadError message={error} retry={reload} /> : data && now ? <Arrive>
        <SettingsForm start={data} now={now} saved={setLatest} />
        <div className="divide-y divide-line border-b border-line"><DeleteCaller />{!now.is_demo && <DeleteAccount name={now.name} />}</div>
      </Arrive> : <div aria-busy="true" aria-label="Loading" className="h-[38rem] border-y border-line" />}
    </OwnerShell>
  );
}

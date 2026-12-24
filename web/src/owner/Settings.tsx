import { useRef, useState, type FormEvent, type ReactNode } from 'react';
import { useNavigate } from 'react-router';
import { toast } from 'sonner';
import { api, signInPath, useLoad, type ApiError } from '@/api';
import { brand } from '@/brand';
import { LoadError, Shell } from '@/ui/Shell';
import { Button, Field, PageHeader, Pick, Status } from '@/ui/kit';

interface Business { name: string; timezone: string; contact_name: string; contact_phone: string; is_demo: boolean }

const ZONES = [
  ['Asia/Kolkata', 'India (IST)'], ['Asia/Dubai', 'Dubai'], ['Asia/Singapore', 'Singapore'], ['Australia/Sydney', 'Sydney'], ['Europe/London', 'London'], ['Europe/Berlin', 'Berlin and Paris'],
  ['America/New_York', 'US Eastern'], ['America/Chicago', 'US Central'], ['America/Denver', 'US Mountain'], ['America/Los_Angeles', 'US Pacific'],
];

function SettingsForm({ start, saved }: { start: Business; saved: (b: Business) => void }) {
  const navigate = useNavigate();
  const form = useRef<HTMLFormElement>(null);
  const [zone, setZone] = useState(start.timezone);
  const [busy, setBusy] = useState(false);
  const [wrong, setWrong] = useState<Record<string, string>>({});
  const zones = ZONES.some(([z]) => z === start.timezone) ? ZONES : [[start.timezone, start.timezone.replaceAll('_', ' ')], ...ZONES];
  const text = (id: 'name' | 'contact_name' | 'contact_phone') => ({ id, name: id, className: 'input', defaultValue: start[id], 'aria-invalid': !!wrong[id], onChange: () => wrong[id] && setWrong({ ...wrong, [id]: '' }) });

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
      <Group title="Your business" text="Agents use this name on calls.">
        <Field label="Business name" htmlFor="name" error={wrong.name}><input {...text('name')} autoComplete="organization" maxLength={80} /></Field>
        <Field label="Time zone" htmlFor="timezone" error={wrong.timezone} hint="Bookings and daily totals follow this clock.">
          <Pick id="timezone" label="Time zone" value={zone} onChange={setZone} options={zones.map(([value, label]) => ({ value, label }))} />
        </Field>
      </Group>
      <Group title="Who takes over" text="When a caller needs a person, the agent puts them through to this number. If nobody picks up, it takes a message.">
        <Field label="Name" htmlFor="contact_name" error={wrong.contact_name}><input {...text('contact_name')} autoComplete="name" maxLength={80} /></Field>
        <Field label="Phone number" htmlFor="contact_phone" error={wrong.contact_phone} hint="Indian numbers work without +91. Leave both empty and agents only take messages.">
          <input {...text('contact_phone')} type="tel" autoComplete="tel" inputMode="tel" maxLength={40} />
        </Field>
      </Group>
      <div className="grid gap-x-16 py-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]"><Button type="submit" variant="primary" aria-disabled={busy} className="justify-self-start lg:col-start-2">{busy ? 'Saving…' : 'Save changes'}</Button></div>
    </form>
  );
}

const Group = ({ title, text, children }: { title: string; text: string; children: ReactNode }) => (
  <section className="grid gap-x-16 gap-y-5 py-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">
    <div>
      <h2 className="text-lg font-semibold tracking-[-0.01em]">{title}</h2>
      <p className="mt-1 max-w-[42ch] text-ink-2">{text}</p>
    </div>
    <div className="grid max-w-[27rem] gap-5">{children}</div>
  </section>
);

export default function Settings() {
  const { data, error, reload } = useLoad<Business>('owner', '/business');
  const [latest, setLatest] = useState<Business>();
  const now = latest ?? data;
  return (
    <Shell area="owner" name={now?.name}>
      <title>{`Settings, ${brand.name}`}</title>
      <PageHeader title="Settings">{now?.is_demo && <Status tone="plain">Demo business</Status>}</PageHeader>
      {error ? <LoadError message={error} retry={reload} /> : data ? <SettingsForm start={data} saved={setLatest} /> : <div aria-busy="true" aria-label="Loading" className="h-[38rem] border-y border-line" />}
    </Shell>
  );
}

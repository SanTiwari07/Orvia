import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router';
import { api, type ApiError } from '@/api';
import { brand } from '@/brand';
import { Logo } from '@/ui/Logo';
import { Button, Field, Working } from '@/ui/kit';
import { Arrive } from '@/ui/motion';

const KINDS = [
  ['private details', 'It asked for a code, PIN, password, or card or bank details'],
  ['pretending', 'It pretended to be someone else'],
  ['threats or money', 'It threatened me or demanded money'],
  ['other', 'Something else'],
] as const;

export default function Report() {
  const form = useRef<HTMLFormElement>(null);
  const title = useRef<HTMLHeadingElement>(null);
  const [wrong, setWrong] = useState<Record<string, string>>({});
  const [problem, setProblem] = useState('');
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  useEffect(() => { if (sent) title.current?.focus(); }, [sent]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBusy(true); setWrong({}); setProblem('');
    try {
      await api('owner', '/reports', { method: 'POST', body: Object.fromEntries(new FormData(form.current!)) });
      setSent(true);
    } catch (e) {
      const { fields, message } = e as ApiError;
      const [first] = Object.keys(fields);
      setWrong(fields);
      if (first) document.getElementById(first)?.focus(); else setProblem(message);
    }
    setBusy(false);
  }
  const text = (id: string, most: number) => ({ id, name: id, maxLength: most, className: 'input', 'aria-invalid': !!wrong[id] });

  return (
    <div className="min-h-dvh bg-surface">
      <title>{`Report an agent, ${brand.name}`}</title>
      <header className="wrap flex h-[5.5rem] items-center"><Link to="/" aria-label={`${brand.name}, home`} className="rounded-lg"><Logo size={40} /></Link></header>
      <main className="wrap grid gap-x-20 gap-y-8 pb-20 pt-4 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)] lg:grid-rows-[auto_1fr] lg:pt-12">
        <Arrive key={`words ${sent}`} rise={10}>
          <h1 ref={title} tabIndex={-1} className="text-3xl font-bold tracking-[-0.035em] outline-none">{sent ? 'Thank you' : 'Report an agent'}</h1>
          <p className="mt-2 max-w-[56ch] text-lg text-ink-2">{sent ? 'A person on our team will read your report and check the business. We don’t send updates, but we may write to you if you left a contact.' : `Did an ${brand.name} agent ask for something it shouldn’t, or say something wrong? Tell us, and a person will look into it.`}</p>
        </Arrive>
        <aside className="self-start rounded-[22px] bg-warn-soft p-6 sm:p-8 lg:col-start-2 lg:row-span-2 lg:row-start-1">
          <h2 className="text-lg font-semibold tracking-[-0.01em]">Did you give out a code or card details?</h2>
          <p className="mt-2">Call your bank now, on the number printed on your card.</p>
          <p className="mt-2">In India, also call <a href="tel:1930" className="link">1930</a>, the national cybercrime helpline, or report it at <a href="https://cybercrime.gov.in" rel="noreferrer" className="link">cybercrime.gov.in</a>.</p>
        </aside>
        <Arrive key={`form ${sent}`} rise={10}>
          {sent ? <Link to="/" className="btn btn-secondary">Go to the home page</Link> : (
            <form ref={form} onSubmit={submit} noValidate className="grid max-w-[34rem] gap-6">
              <Field label="Which business or number was it?" htmlFor="about" error={wrong.about} hint="The name it gave, or the number you called."><input {...text('about', 120)} /></Field>
              <fieldset>
                <legend className="mb-1.5 text-sm font-medium">What did it do?</legend>
                {KINDS.map(([value, label], i) => (
                  <label key={value} className="flex min-h-11 cursor-pointer items-center gap-3 py-1"><input type="radio" name="kind" value={value} defaultChecked={!i} className="size-[1.125rem] shrink-0 accent-primary" />{label}</label>
                ))}
              </fieldset>
              <Field label="What happened?" htmlFor="text" error={wrong.text} hint="Don’t write codes, passwords or card numbers here."><textarea {...text('text', 1000)} rows={5} /></Field>
              <Field label="How can we reach you? (optional)" htmlFor="contact" error={wrong.contact} hint="An email or phone number. We use it only for this report."><input {...text('contact', 120)} /></Field>
              <p role="alert" className="rounded-xl bg-bad-soft px-4 py-3 text-bad empty:hidden">{problem && <Arrive key={problem} rise={-4}>{problem}</Arrive>}</p>
              <Button type="submit" variant="primary" aria-disabled={busy} className="h-12! justify-self-start px-8! text-base! max-sm:w-full"><Working busy={busy} doing="Sending…">Send report</Working></Button>
            </form>
          )}
        </Arrive>
      </main>
    </div>
  );
}

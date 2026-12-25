import { Eye, EyeOff } from 'lucide-react';
import * as m from 'motion/react-m';
import { useRef, useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { api, homePath, type Area, type ApiError } from '@/api';
import { brand } from '@/brand';
import { Logo, Symbol } from '@/ui/Logo';
import { Waveform } from '@/ui/Waveform';
import { Button, cx, Field, Working } from '@/ui/kit';
import { Arrive } from '@/ui/motion';

const TEXT = {
  owner: { title: 'Sign in', lead: 'For business owners.', help: `Accounts are added by the ${brand.name} team for now. If you’ve lost your password, they can set a new one.` },
  admin: { title: 'Admin sign-in', lead: 'For the people who run the service. Business owners have their own page.', help: 'Lost your password or your phone? Fix it on the server with python3 run.py password, or python3 run.py two-step.' },
};

/** A quiet voice either side of the symbol, the same picture as the call card. */
const wave = (i: number, n: number) => { const x = (i / (n - 1)) * 2 - 1; return Math.abs(x) < 0.34 ? 0 : (0.25 + 0.75 * Math.abs(Math.sin(i * 1.9) * Math.sin(i * 0.63))) * (1 - Math.abs(x)) * 1.5; };

const ART = { duration: 0.76, ease: [0.22, 1, 0.36, 1] } as const;

export default function SignIn({ area }: { area: Area }) {
  const navigate = useNavigate();
  const form = useRef<HTMLFormElement>(null);
  const [shown, setShown] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [needsCode, setNeedsCode] = useState(false);
  const deleted = !!useLocation().state?.deleted;
  const text = TEXT[area];

  async function submit(e: FormEvent) {
    e.preventDefault();
    const { email, password, code = '' } = Object.fromEntries(new FormData(form.current!)) as Record<string, string>;
    const field = (id: string) => form.current!.querySelector<HTMLInputElement>(`#${id}`)!;
    const empty = !email.trim() ? 'email' : !password ? 'password' : needsCode && !code.trim() ? 'code' : '';
    if (empty) {
      setError({ email: 'Enter your email address.', password: 'Enter your password.', code: 'Enter the six-digit code from your authenticator app.' }[empty]!);
      return field(empty).focus();
    }
    setBusy(true);
    setError('');
    try {
      await api(area, '/sign-in', { method: 'POST', body: { email, password, code } });
      navigate(homePath[area], { replace: true });
    } catch (e) {
      const { fields, message } = e as ApiError;
      setBusy(false);
      if (fields.code && !needsCode) return setNeedsCode(true); // the password was right, so this is the next step and not a mistake
      setError(message);
      field(fields.code ? 'code' : 'password').select();
    }
  }

  return (
    <div className={cx('grid min-h-dvh bg-surface', area === 'owner' && 'lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]')}>
      <title>{`${text.title}, ${brand.name}`}</title>
      <div className="flex flex-col px-5 py-6 sm:px-10">
        <Link to="/" aria-label={`${brand.name}, home`} className="self-start rounded-lg"><Logo size={40} /></Link>
        <main className="m-auto w-full max-w-[25rem] py-12"><Arrive rise={10}>
          <h1 className="text-3xl font-bold tracking-[-0.035em]">{text.title}</h1>
          <p className="mt-2 text-lg text-ink-2">{text.lead}</p>
          {deleted && <p role="status" className="mt-6 rounded-xl bg-good-soft px-4 py-3 text-good">Your account and everything in it were deleted.</p>}
          <form ref={form} onSubmit={submit} noValidate className="mt-8 flex flex-col gap-5">
            <Field label="Email" htmlFor="email"><input id="email" name="email" type="email" autoComplete="username" inputMode="email" autoCapitalize="none" spellCheck={false} className="input" /></Field>
            <Field label="Password" htmlFor="password">
              <div className="relative">
                <input id="password" name="password" type={shown ? 'text' : 'password'} autoComplete="current-password" aria-describedby="problem" className="input pr-12" />
                <button type="button" aria-label={shown ? 'Hide password' : 'Show password'} onClick={() => setShown(!shown)} className="absolute inset-y-0 right-0 grid w-11 place-items-center rounded-[10px] text-ink-2 hover:text-ink">{shown ? <EyeOff size={18} /> : <Eye size={18} />}</button>
              </div>
            </Field>
            {needsCode && (
              <Arrive rise={-6}><Field label="Six-digit code" htmlFor="code" hint="Open your authenticator app. The code changes every 30 seconds.">
                <input id="code" name="code" inputMode="numeric" autoComplete="one-time-code" maxLength={7} autoFocus aria-describedby="problem" className="input text-lg tabular-nums tracking-[0.2em]" />
              </Field></Arrive>
            )}
            <p id="problem" role="alert" className={cx('rounded-xl bg-bad-soft px-4 py-3 text-bad empty:hidden')}>{error && <Arrive key={error} rise={-4}>{error}</Arrive>}</p>
            <Button type="submit" variant="primary" aria-disabled={busy} onClick={(e) => busy && e.preventDefault()} className="h-12! text-base!"><Working busy={busy} doing="Signing in…">Sign in</Working></Button>
          </form>
          <p className="mt-8 text-sm text-ink-3">{text.help}</p>
        </Arrive></main>
      </div>
      {area === 'owner' && (
        <div aria-hidden className="tint sign-in-art m-4 ml-0 hidden place-items-center lg:grid">
          <m.div initial={{ opacity: 0, scaleY: 0.25 }} animate={{ opacity: 1, scaleY: 1 }} transition={ART} className="col-start-1 row-start-1 w-[78%]"><Waveform active={false} bars={55} read={wave} className="h-36" /></m.div>
          <m.span initial={{ scale: 1.18 }} animate={{ scale: 1.25 }} transition={ART} className="rings col-start-1 row-start-1 m-0!"><Symbol size={92} /></m.span>
        </div>
      )}
    </div>
  );
}

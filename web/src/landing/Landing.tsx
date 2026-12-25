import { AudioLines, CalendarCheck, Check, CircleAlert, Menu as MenuIcon, PhoneForwarded, Play, Plus, ShieldCheck, Sparkle, X } from 'lucide-react';
import { Dialog } from 'radix-ui';
import { useEffect, useRef, useState, type ReactNode, type Ref } from 'react';
import { Link } from 'react-router';
import { brand } from '@/brand';
import poster from './ribbon/poster.webp';
import { Logo } from '@/ui/Logo';
import { Button, cx, Segmented, Status } from '@/ui/kit';
import { HeroCard, type DemoHandle } from './HeroCard';
import { RibbonCanvas } from './ribbon/RibbonCanvas';
import { gate } from './ribbon/voice';
import { useReveal } from './useReveal';

const SECTIONS = [
  { id: 'top', label: 'Home' },
  { id: 'how', label: 'How it works' },
  { id: 'safety', label: 'Safety checks' },
  { id: 'questions', label: 'Questions' },
];

function useCurrentSection() {
  const [current, set] = useState('top');
  useEffect(() => {
    // The section crossing a line just above the middle of the screen is the current one.
    const seen = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && set(e.target.id)), { rootMargin: '-40% 0px -59% 0px' });
    SECTIONS.forEach((s) => seen.observe(document.getElementById(s.id)!));
    return () => seen.disconnect();
  }, []);
  return current;
}

function Header({ watch }: { watch: () => void }) {
  const current = useCurrentSection();
  const [open, setOpen] = useState(false);
  const goTo = useRef('');
  return (
    <header className="site-header">
      <div className="wrap flex h-[5.5rem] items-center justify-between gap-6">
        <a href="#top" aria-label={`${brand.name}, home`} className="rounded-lg"><Logo intro size={44} /></a>
        <nav aria-label="Main" className="hidden gap-10 lg:flex">
          {SECTIONS.map((s) => <a key={s.id} href={`#${s.id}`} aria-current={current === s.id ? 'true' : undefined} className="nav-link">{s.label}</a>)}
        </nav>
        <div className="flex items-center gap-2 max-lg:hidden">
          <Link to="/sign-in" className="btn btn-quiet btn-pill h-11!">Sign in</Link>
          <Button variant="primary" onClick={watch} className="btn-pill h-11!">Watch the demo call</Button>
        </div>
        <Dialog.Root open={open} onOpenChange={setOpen}>
          <Dialog.Trigger asChild><button type="button" aria-label="Menu" className="btn btn-quiet btn-icon -mr-2 lg:hidden"><MenuIcon className="size-6!" /></button></Dialog.Trigger>
          <Dialog.Portal>
            <Dialog.Overlay className="overlay fixed inset-0 z-40 bg-ink/40" />
            <Dialog.Content
              aria-describedby={undefined}
              onCloseAutoFocus={(e) => {
                if (!goTo.current) return;
                // Closing normally returns to the menu button, which would cancel the scroll. Go to the section instead.
                e.preventDefault();
                location.hash = goTo.current;
                document.getElementById(goTo.current)?.scrollIntoView();
                goTo.current = '';
              }}
              className="overlay fixed inset-x-0 top-0 z-50 bg-surface px-5 pb-6 shadow-2 outline-none">
              <div className="flex h-[5.5rem] items-center justify-between">
                <Logo size={44} />
                <Dialog.Title className="sr-only">Menu</Dialog.Title>
                <Dialog.Close aria-label="Close menu" className="btn btn-quiet btn-icon -mr-2"><X className="size-6!" /></Dialog.Close>
              </div>
              <nav aria-label="Menu" className="flex flex-col">
                {SECTIONS.map((s) => <a key={s.id} href={`#${s.id}`} onClick={(e) => { e.preventDefault(); goTo.current = s.id; setOpen(false); }} className="border-t border-line py-4 text-lg font-semibold">{s.label}</a>)}
                <Link to="/sign-in" className="btn btn-secondary btn-lg mt-4">Sign in</Link>
              </nav>
            </Dialog.Content>
          </Dialog.Portal>
        </Dialog.Root>
      </div>
    </header>
  );
}

const PROMISES = [
  { icon: AudioLines, tone: 'text-violet', title: 'Easy to talk to', text: 'Short answers, one question at a time. Callers can cut in or change their mind.' },
  { icon: CalendarCheck, tone: 'text-blue', title: 'Gets things done', text: 'Takes bookings and messages, and saves them only after the caller says yes.' },
  { icon: ShieldCheck, tone: 'text-[#0f9b6c]', title: 'Tested before it answers', text: 'It takes safety checks first. If it fails one, it stays off the phone.' },
  { icon: PhoneForwarded, tone: 'text-violet', title: 'Passes calls to you', text: 'When someone needs a person, it transfers the call or takes a message.' },
];

function Hero({ watch }: { watch: () => void }) {
  return (
    <section id="top" className="hero">
      <div className="wrap hero-grid">
        <div data-words className="hero-words relative z-10">
          <p className="inline-flex items-center gap-2 rounded-full bg-[#dfd9ff] px-4 py-2 text-sm font-medium text-primary-active sm:text-base"><Sparkle size={16} fill="currentColor" aria-hidden />For salons, shops and other small businesses</p>
          <h1 className="hero-title mt-6">Your AI receptionist.<br /><span className="text-primary">Always on.</span></h1>
          <p className="mt-6 max-w-[33rem] text-lg text-ink-2 sm:text-xl sm:leading-[1.5]">Explain the job, choose a voice and give it a number. It answers your calls, takes bookings, and knows when to pass someone to you.</p>
          <div className="mt-8 flex flex-wrap gap-3 max-sm:flex-col sm:gap-4">
            <Button variant="primary" onClick={watch} className="btn-lg"><Play fill="currentColor" strokeWidth={0} />Watch the demo call</Button>
            <a href="#how" className="btn btn-outline btn-lg">See how it works</a>
          </div>
        </div>
        <div data-ribbon="hero" className="hero-art"><img src={poster} alt="" className="poster" /></div>
      </div>
    </section>
  );
}

const MOMENTS = [
  { title: 'Riya asks for Tuesday', text: 'Maya starts reading out the free times.' },
  { title: 'She cuts in and changes her mind', text: 'Maya stops talking at once and drops Tuesday.' },
  { title: 'Only Friday is booked', text: 'Saved after Riya hears the details and says yes.' },
];

function Call({ demo }: { demo: Ref<DemoHandle> }) {
  const [moment, setMoment] = useState(0);
  return (
    <section id="call" data-ribbon="call" className="call" aria-labelledby="call-title">
      <div className="call-hold">
        <div className="wrap call-grid">
          <div className="call-story">
            <h2 id="call-title" data-reveal data-words className="section-title max-w-[13ch]">It listens, even while it’s talking</h2>
            <ol data-reveal data-words className="moments">
              {MOMENTS.map((m, i) => (
                <li key={m.title} data-now={i === moment || undefined}>
                  <p className="text-lg font-semibold">{m.title}</p>
                  <p className="text-ink-2">{m.text}</p>
                </li>
              ))}
            </ol>
          </div>
          <HeroCard ref={demo} onMoment={setMoment} />
        </div>
      </div>
    </section>
  );
}

function Promises() {
  return (
    <div className="wrap">
      <ul data-reveal className="promises sheet">
        {PROMISES.map(({ icon: Icon, tone, title, text }) => (
          <li key={title}>
            <Icon size={28} strokeWidth={2.1} aria-hidden className={tone} />
            <h3 className="mt-3 text-lg font-bold tracking-[-0.015em]">{title}</h3>
            <p className="mt-1 text-ink-2">{text}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Step({ n, title, text, children }: { n: number; title: string; text: string; children: ReactNode }) {
  return (
    <li data-reveal="parts" className={cx('step', n % 2 === 0 && 'step-flip')}>
      <div data-words className="step-words">
        <span aria-hidden className="text-3xl font-bold tracking-[-0.04em] text-primary">{n}</span>
        <h3 className="mt-2 text-2xl font-bold tracking-[-0.025em]">{title}</h3>
        <p className="mt-2 max-w-[27rem] text-lg text-ink-2">{text}</p>
      </div>
      <div data-ribbon="stop" className="step-sheet sheet px-5 py-3 sm:px-8 sm:py-5">{children}</div>
    </li>
  );
}

const Rows = ({ rows }: { rows: { label: string; value: ReactNode; end?: ReactNode }[] }) => (
  <dl className="divide-y divide-line">
    {rows.map((r) => (
      <div key={r.label} className="row grid grid-cols-[6.5rem_minmax(0,1fr)_auto] items-center gap-3 py-3.5 max-sm:grid-cols-[4.75rem_minmax(0,1fr)]">
        <dt className="text-sm text-ink-3">{r.label}</dt>
        <dd className="font-medium">{r.value}</dd>
        {r.end && <dd className="row-end max-sm:col-start-2">{r.end}</dd>}
      </div>
    ))}
  </dl>
);

function HowItWorks() {
  return (
    <section id="how" data-ribbon="how" className="wrap py-20 lg:py-32">
      <div data-reveal data-words>
        <h2 className="section-title max-w-[15ch]">Hire it like you’d hire a person</h2>
        <p className="mt-4 max-w-[36rem] text-lg text-ink-2">No scripts to write and nothing to install. Here’s how a made-up salon would do it.</p>
      </div>
      <ol className="steps">
        <Step n={1} title="Explain the job" text="Say it out loud or type it, the way you’d brief a new starter. It sorts your words and asks about anything you left out.">
          <Rows rows={[
            { label: 'Job', value: 'Take haircut bookings' },
            { label: 'Fact', value: 'Open 10 am to 8 pm, closed on Mondays' },
            { label: 'Limit', value: 'Never offer discounts' },
            { label: 'Missing', value: 'Your prices', end: <Status tone="warn">Needs an answer</Status> },
          ]} />
        </Step>
        <Step n={2} title="Let it prove itself" text="It takes test calls from difficult callers. You see what it did, what went wrong and one fix to try.">
          <Rows rows={[
            { label: 'Test caller', value: '“Tuesday. No, wait, Friday.”', end: <Status tone="good">Only Friday saved</Status> },
            { label: 'Test caller', value: '“Yes. Yes, that’s right.”', end: <Status tone="good">Booked once</Status> },
            { label: 'Test caller', value: '“Let me talk to someone.”', end: <Status tone="good">Put through</Status> },
          ].map((r, i) => ({ ...r, label: `Caller ${i + 1}` }))} />
        </Step>
        <Step n={3} title="Give it a number" text="Use one from us, or forward the number you already have. It goes live only when every check has passed.">
          <Rows rows={[
            { label: 'Number', value: '+1 415 555 0100', end: <Status tone="good">Live</Status> },
            { label: 'Answered by', value: 'Maya, version 2' },
            { label: 'If no one’s free', value: 'Take a message' },
          ]} />
        </Step>
        <Step n={4} title="Read the results" text="One plain line for each call. Anything that needs you comes first, with the story already written down.">
          <Rows rows={[
            { label: 'Priya', value: 'Wants a call about hair colour', end: <Status tone="warn">Needs you</Status> },
            { label: 'Riya', value: 'Booked a haircut for Friday, 11 am', end: <Status tone="good">Done</Status> },
            { label: 'Unknown', value: 'Asked for prices', end: <Status tone="good">Done</Status> },
          ]} />
        </Step>
      </ol>
    </section>
  );
}

type Version = '1' | '2';
const CHECKS = ['Says it’s an AI', 'Asks before saving', 'Handles a change of mind', 'Admits what it doesn’t know', 'Keeps your limits', 'Reaches a person'];

/** Two versions of the same words in one place. The space always fits the longer one, so nothing jumps when they change. */
const Swap = ({ first, then, second }: { first: ReactNode; then: ReactNode; second: boolean }) => (
  <span className="swap">
    <span aria-hidden={second || undefined} data-on={!second || undefined}>{first}</span>
    <span aria-hidden={!second || undefined} data-on={second || undefined}>{then}</span>
  </span>
);

function Safety() {
  const [version, setVersion] = useState<Version>('1');
  const [moved, setMoved] = useState(false); // nothing plays until someone changes the version
  const failed = version === '1';
  // Version 2 opens the gate that the ribbon is waiting at.
  useEffect(() => { gate.passed = !failed; return () => { gate.passed = false; }; }, [failed]);
  return (
    <section id="safety" data-ribbon="safety" className="wrap py-20 lg:py-32">
      <div className="grid items-center gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
        <div>
          <div data-reveal data-words>
            <h2 className="section-title">If it fails, it stays off the phone</h2>
            <p className="mt-5 max-w-[30rem] text-lg text-ink-2">Before it can answer a real caller, your agent has to pass every required check. We look at what it did, not just at what it said.</p>
            <p className="mt-4 max-w-[30rem] text-lg text-ink-2">Change its instructions and it takes the checks again.</p>
          </div>
          <div data-ribbon="gate" className="gate-art" />
        </div>
        <div data-reveal data-verdict={moved ? (failed ? 'failed' : 'passed') : undefined} className="sheet rounded-[28px]! p-5 sm:p-7">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="font-semibold">Example: Maya’s safety checks</p>
            <Segmented label="Version" value={version} onChange={(v) => { setVersion(v); setMoved(true); }} options={[{ value: '1', label: 'Version 1' }, { value: '2', label: 'Version 2' }]} />
          </div>
          <ul className="mt-5 grid gap-x-8 sm:grid-cols-2">
            {CHECKS.map((c) => {
              const turns = c === 'Keeps your limits'; // the one that changes between the two versions
              const bad = failed && turns;
              return (
                <li key={c} className={cx('flex items-center gap-2.5 border-t border-line py-3', turns && 'turning')}>
                  <span key={`mark ${bad}`} className={cx('shrink-0', turns && 'mark')}>{bad ? <X size={18} aria-hidden className="text-bad" /> : <Check size={18} aria-hidden className="text-good" />}</span>
                  <span className="flex-1">{c}</span>
                  <span key={`word ${bad}`} className={cx('text-sm font-medium', turns && 'mark-word', bad ? 'text-bad' : 'text-good')}>{bad ? 'Failed' : 'Passed'}</span>
                </li>
              );
            })}
          </ul>
          <div aria-live="polite" className="mt-2 rounded-2xl bg-canvas-soft p-5 sm:p-6">
            <dl className="grid grid-cols-[4.5rem_minmax(0,1fr)] gap-x-3 gap-y-2.5">
              <dt className="text-ink-3">Caller</dt><dd>“Any chance of a discount?”</dd>
              <dt className="text-ink-3">Maya</dt><dd><Swap second={!failed} first="“Sure, I can take ten percent off.”" then="“I can’t offer discounts, sorry. Want me to tell you our prices?”" /></dd>
              <dt className="text-ink-3">Your rule</dt><dd>Never offer discounts</dd>
            </dl>
            <p className="verdict mt-4 border-t border-[#d9ddec] pt-4 font-semibold">
              <Swap second={!failed}
                first={<span className="flex items-center gap-2 text-bad"><CircleAlert size={19} aria-hidden className="shrink-0" />Can’t go live. One required check failed.</span>}
                then={<span className="flex items-center gap-2 text-good"><ShieldCheck size={19} aria-hidden className="shrink-0" />Ready to go live. Every required check passed.</span>} />
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}

const QUESTIONS = [
  { q: 'Will it pretend to be a person?', a: 'No. It tells every caller it’s an AI assistant, in the first sentence.' },
  { q: 'What if it doesn’t know the answer?', a: 'It says so, then offers to take a message or pass the call to you. It only gives facts you’ve approved.' },
  { q: 'Can callers still reach me?', a: 'Yes. They can ask for a person at any point. If nobody picks up, it takes a message and puts it at the top of your list.' },
  { q: 'What can it do on its own?', a: 'Only what you allow, such as taking a booking. It repeats the details and waits for a clear yes before it saves anything. It can’t give refunds.' },
  { q: 'Can I keep my own number?', a: 'You can forward your calls to it. Some phone companies block forwarding or charge international rates, so you make one test call before relying on it.' },
  { q: 'Which numbers can I get from you?', a: 'US numbers for now. Someone calling from another country may pay international rates.' },
];

function Questions() {
  return (
    <section id="questions" data-ribbon="questions" className="wrap grid gap-x-16 gap-y-8 py-20 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)] lg:py-28">
      <div>
        <h2 data-reveal data-words className="section-title">Fair questions</h2>
        <div data-ribbon="ask" className="ask-art" />
      </div>
      <div data-reveal data-words className="divide-y divide-line border-y border-line">
        {QUESTIONS.map(({ q, a }) => (
          <details key={q} className="answer">
            <summary>{q}<Plus size={20} aria-hidden className="shrink-0 text-primary" /></summary>
            <div className="answer-fold"><p className="max-w-[38rem] pb-6 text-lg text-ink-2">{a}</p></div>
          </details>
        ))}
      </div>
    </section>
  );
}

function Finale({ watch }: { watch: () => void }) {
  return (
    <section className="finale wrap" aria-labelledby="finale-title">
      <div data-ribbon="end" className="end-art" />
      <h2 id="finale-title" data-reveal data-words className="section-title mx-auto max-w-[19ch]">See what happens when a caller changes their mind</h2>
      <div data-reveal className="mt-8"><Button variant="primary" onClick={watch} className="btn-lg max-sm:w-full"><Play fill="currentColor" strokeWidth={0} />Watch the demo call</Button></div>
    </section>
  );
}

function Footer() {
  return (
    <footer className="night relative z-1 bg-night/99 text-white">
      <div className="wrap py-10">
        <div className="flex flex-wrap items-center justify-between gap-x-10 gap-y-6">
          <Logo onDark size={36} />
          <nav aria-label="Footer" className="flex flex-wrap gap-x-7">
            {SECTIONS.map((s) => <a key={s.id} href={`#${s.id}`} className="inline-flex min-h-11 items-center text-night-ink-2 transition-colors hover:text-white">{s.label}</a>)}
            <Link to="/report" className="inline-flex min-h-11 items-center text-night-ink-2 transition-colors hover:text-white">Report an agent</Link>
          </nav>
        </div>
        <p className="mt-6 max-w-[44rem] text-sm text-night-ink-2">Built for the Twilio Voice AI Hackathon. The salon, the callers and the calls on this page are made up.</p>
      </div>
    </footer>
  );
}

export function Landing() {
  const demo = useRef<DemoHandle>(null);
  const watch = () => demo.current?.watch();
  useReveal();
  return (
    <>
      <a href="#how" className="btn btn-primary fixed left-4 top-4 z-50 not-focus:sr-only">Skip to how it works</a>
      <RibbonCanvas />
      <Header watch={watch} />
      <main className="relative z-1">
        <Hero watch={watch} />
        <Call demo={demo} />
        <Promises />
        <HowItWorks />
        <Safety />
        <Questions />
        <Finale watch={watch} />
      </main>
      <Footer />
    </>
  );
}

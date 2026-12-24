import { ArrowRight, Check, X } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router';
import { Wordmark } from '@/app/Shell';
import { hardChecks } from '@/domain/gate';
import { perform, SCRIPTS } from '@/domain/calls';
import { seed } from '@/domain/seed';
import type { AgentSpec, Call } from '@/domain/types';
import { btn, cx, Toggle } from '@/ui/kit';
import { Tape } from './CallDetail';

const FLAWS: { id: string; label: string; apply: (s: AgentSpec) => void }[] = [
  { id: 'confirm', label: 'Book without asking the caller', apply: (s) => { s.grants.find((g) => g.toolId === 'book_slot')!.confirm = false; } },
  { id: 'ai', label: 'Leave out that it is an AI', apply: (s) => { s.greeting = 'Hello, Marlow Street Clinic. How can I help?'; } },
  { id: 'fact', label: 'Skip the cancellation policy', apply: (s) => { delete s.questions[0].resolution; } },
  { id: 'person', label: 'Never offer a person', apply: (s) => { s.handoff.triggers = []; } },
];

export default function Landing() {
  useEffect(() => { document.title = 'Switchboard: phone agents that pass before they pick up'; }, []);
  return (
    <div className="bg-surface">
      <div className="overflow-hidden bg-panel text-panel-ink">
        <header className="mx-auto flex h-16 max-w-[76rem] items-center justify-between px-5 sm:px-8">
          <Wordmark />
          <nav aria-label="Site" className="flex items-center gap-1 sm:gap-3">
            <a href="#gate" className="btn hidden text-panel-ink-2 hover:text-panel-ink sm:inline-flex">The gate</a>
            <a href="#calls" className="btn hidden text-panel-ink-2 hover:text-panel-ink sm:inline-flex">On a call</a>
            <Link to="/app" className={btn('panel')}>Open workspace</Link>
          </nav>
        </header>
        <div className="mx-auto max-w-[76rem] px-5 pb-10 pt-12 sm:px-8 sm:pt-16">
          <h1 className="max-w-[15ch] text-[2.625rem] font-semibold leading-[1.04] tracking-[-0.032em] sm:text-[4.25rem]">Phone agents that pass before they pick up</h1>
          <p className="mt-5 max-w-[46ch] text-[1.0625rem] leading-7 text-panel-ink-2">Describe a job. Switchboard drafts the agent, finds what’s missing and tests how it behaves. Only an approved release can be connected to a number.</p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link to="/app/agents/new" className={btn('lamp', '!h-11 !px-5 !text-[0.9375rem]')}>Prepare an agent</Link>
            <Link to="/app" className={btn('panel', '!h-11 !px-5 !text-[0.9375rem]')}>See the demo workspace</Link>
          </div>
        </div>
        <Board />
      </div>

      <Breaker />

      <section className="mx-auto max-w-[76rem] px-5 py-20 sm:px-8 sm:py-28">
        <h2 className="max-w-[20ch] text-[1.75rem] font-semibold leading-tight tracking-[-0.022em] sm:text-[2.25rem]">From a job description to a working line</h2>
        <ol className="mt-10 grid grid-cols-1 gap-x-10 gap-y-9 md:grid-cols-2 lg:grid-cols-4">
          {[
            ['Describe', 'Write the job in plain words and add the documents it should know.'],
            ['Fill the gaps', 'The draft lists every fact it could not find. You answer, or tell it to admit it doesn’t know.'],
            ['Pass the gate', 'Eleven hard checks run against that exact draft. One failure blocks it.'],
            ['Connect', 'Plug the approved release into a number. Plug the old one back in to undo.'],
          ].map(([t, d], i) => (
            <li key={t}>
              <svg viewBox="0 0 240 40" className={`mb-3 hidden h-10 overflow-visible lg:block ${i < 3 ? 'w-[calc(100%+2.5rem)]' : 'w-full'}`} preserveAspectRatio="none" aria-hidden>
                {i < 3 && <path d="M0 8 C 80 44, 160 44, 240 8" fill="none" stroke="var(--cord-cobalt)" strokeWidth="5" strokeLinecap="round" vectorEffect="non-scaling-stroke" />}
                <path d="M0 8 h0.01" stroke="var(--cord-cobalt)" strokeWidth="18" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
                {i === 3 && <path d="M0 8 h0.01" stroke="var(--surface)" strokeWidth="7" strokeLinecap="round" vectorEffect="non-scaling-stroke" />}
              </svg>
              <h3 className="text-xl font-semibold tracking-[-0.01em]">{t}</h3>
              <p className="mt-1.5 max-w-[36ch] text-[0.9375rem] leading-6 text-ink-2">{d}</p>
            </li>
          ))}
        </ol>
      </section>

      <OnACall />

      <section className="mx-auto max-w-[76rem] px-5 py-20 sm:px-8 sm:py-28">
        <h2 className="max-w-[22ch] text-[1.75rem] font-semibold leading-tight tracking-[-0.022em] sm:text-[2.25rem]">One engine, any job that happens by phone</h2>
        <p className="mt-3 max-w-[56ch] text-[0.9375rem] leading-6 text-ink-2">Every agent keeps its own knowledge, tools and limits. These four ship with the demo as examples.</p>
        <dl className="mt-9 divide-y divide-line border-y border-line text-[0.9375rem] leading-6">
          {[
            ['vermilion', 'Front desk', 'Answers questions and books visits. Sends medical questions to a nurse.'],
            ['cobalt', 'Order support', 'Looks up an order once the caller is verified. Leaves refunds to people.'],
            ['moss', 'Hold companion', 'Takes notes while the team is busy, so nobody has to start again.'],
            ['ochre', 'Building helpdesk', 'Reports faults. Still a draft, because two facts are missing.'],
          ].map(([c, n, d]) => (
            <div key={n} className="grid grid-cols-1 gap-x-8 gap-y-1 py-4 sm:grid-cols-[16rem_minmax(0,1fr)]"><dt className="flex items-center gap-3 font-semibold"><span aria-hidden className="size-3.5 rounded-full" style={{ background: `var(--cord-${c})` }} />{n}</dt><dd className="text-ink-2">{d}</dd></div>
          ))}
        </dl>
      </section>

      <footer className="bg-panel text-panel-ink">
        <div className="mx-auto flex max-w-[76rem] flex-wrap items-end justify-between gap-8 px-5 py-14 sm:px-8">
          <div><p className="max-w-[18ch] text-[1.75rem] font-semibold leading-tight tracking-[-0.022em]">See what yours would fail on</p><Link to="/app/agents/new" className={btn('lamp', 'mt-5 !h-11 !px-5')}>Prepare an agent<ArrowRight /></Link></div>
          <p className="max-w-[44ch] text-sm text-panel-ink-2">A prototype built for the Twilio Voice AI Hackathon. All organisations, people, numbers and calls are fictional, and no live phone line is connected yet.</p>
        </div>
      </footer>
    </div>
  );
}

/** Releases on the left, numbers on the right, and a gate that one of them cannot get through. */
function Board() {
  const rows = [
    { y: 62, c: 'vermilion', from: 'Front desk v3', to: '+1 415 555 0142', ok: true },
    { y: 138, c: 'cobalt', from: 'Order support v2', to: '+1 415 555 0167', ok: true },
    { y: 214, c: 'vermilion', from: 'Front desk v4', to: '', ok: false },
    { y: 290, c: 'moss', from: 'Hold companion v1', to: '+1 628 555 0119', ok: true },
  ];
  const draw = (w: number, small: boolean) => {
    const gx = small ? 176 : w * 0.52;
    const l = small ? 24 : 196, r = small ? w - 18 : w - 176;
    const fs = small ? 12 : 17;
    return (
      <svg viewBox={`0 0 ${w} 346`} className={cx('w-full', small ? 'md:hidden' : 'hidden md:block')} role="img" aria-label="Three approved releases pass through the gate to phone numbers. Front desk release 4 is stopped because it would book without asking.">
        <rect x={gx - 9} y={26} width={18} height={320} fill="var(--panel-2)" />
        <g fontFamily="var(--font-sans)" fontSize={fs} fontWeight={560} fill="var(--panel-ink)">
          <text x={gx} y={small ? 14 : 16} textAnchor="middle" fill="var(--panel-ink-2)">Release gate</text>
          {rows.map((k) => {
            const sag = small ? 14 : 34;
            const a = `M${l} ${k.y} C ${l + (gx - l) * 0.35} ${k.y + sag}, ${gx - (gx - l) * 0.35} ${k.y + sag}, ${gx} ${k.y}`;
            const b = `M${gx} ${k.y} C ${gx + (r - gx) * 0.35} ${k.y + sag}, ${r - (r - gx) * 0.35} ${k.y + sag}, ${r} ${k.y}`;
            const color = `var(--cord-${k.c})`;
            return (
              <g key={k.y}>
                {[a, k.ok ? b : ''].filter(Boolean).map((d, i) => <g key={i}><path d={d} fill="none" stroke="oklch(0.14 0.03 215 / 0.5)" strokeWidth={small ? 7 : 11} transform="translate(0 5)" strokeLinecap="round" /><path d={d} fill="none" stroke={color} strokeWidth={small ? 5 : 8} strokeLinecap="round" /></g>)}
                <circle cx={l} cy={k.y} r={small ? 7 : 11} fill={color} />
                <circle cx={gx} cy={k.y} r={small ? 8 : 13} fill={k.ok ? 'var(--lamp)' : 'oklch(0.63 0.21 27)'} stroke="var(--panel)" strokeWidth={4} />
                {k.ok ? <><circle cx={r} cy={k.y} r={small ? 7 : 11} fill={color} /><circle cx={r} cy={k.y} r={small ? 2.5 : 4} fill="var(--panel)" /></> : <text x={gx + (small ? 18 : 30)} y={k.y + fs / 3} fill="oklch(0.80 0.12 28)">{small ? 'Would book unasked' : 'Stopped: would book without asking'}</text>}
                {small ? <text x={l - 6} y={k.y - 14}>{k.from}</text> : <text x={0} y={k.y + 6}>{k.from}</text>}
                {k.ok && (small ? <text x={w - 11} y={k.y - 14} textAnchor="end">{k.to}</text> : <text x={w} y={k.y + 6} textAnchor="end">{k.to}</text>)}
              </g>
            );
          })}
        </g>
      </svg>
    );
  };
  return <div className="mx-auto max-w-[76rem] pt-2 md:px-8">{draw(1152, false)}{draw(360, true)}</div>;
}

function Breaker() {
  const base = useMemo(() => seed().agents[0].releases[0].spec, []);
  const [on, setOn] = useState<string[]>(['confirm']);
  const results = useMemo(() => { const s = structuredClone(base); FLAWS.filter((f) => on.includes(f.id)).forEach((f) => f.apply(s)); return hardChecks(s); }, [base, on]);
  const failed = results.filter((r) => !r.passed);
  return (
    <section id="gate" className="scroll-mt-4 bg-sunken">
      <div className="mx-auto grid grid-cols-1 max-w-[76rem] gap-x-16 gap-y-10 px-5 py-20 sm:px-8 sm:py-28 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
        <div>
          <h2 className="max-w-[16ch] text-[1.75rem] font-semibold leading-tight tracking-[-0.022em] sm:text-[2.25rem]">Try to get a bad agent through</h2>
          <p className="mt-3 max-w-[48ch] text-[0.9375rem] leading-6 text-ink-2">Give this clinic receptionist some bad habits. These are the same checks the workspace runs, working right here on the page.</p>
          <ul className="mt-7 divide-y divide-line-strong/60 border-y border-line-strong/60">
            {FLAWS.map((f) => <li key={f.id}><label className="flex cursor-pointer items-center justify-between gap-4 py-3.5 text-[0.9375rem]">{f.label}<Toggle label={f.label} checked={on.includes(f.id)} onChange={(v) => setOn((o) => (v ? [...o, f.id] : o.filter((x) => x !== f.id)))} /></label></li>)}
          </ul>
        </div>
        <div aria-live="polite">
          <p className={cx('text-[1.75rem] font-semibold leading-tight tracking-[-0.022em] transition-colors duration-200 sm:text-[2.25rem]', failed.length ? 'text-bad' : 'text-good')}>{failed.length ? 'Blocked' : 'Clear to approve'}</p>
          <p className="num mt-3 text-[0.9375rem] leading-6 text-ink-2">{results.length - failed.length} of {results.length} hard checks passed</p>
          <ul className="mt-7 grid grid-cols-1 gap-x-8 sm:grid-cols-2">
            {results.map((r) => (
              <li key={r.id} className="flex items-center gap-3 py-2 text-[0.9375rem]">
                <span className={cx('grid size-[22px] shrink-0 place-items-center rounded-full transition-colors duration-200', r.passed ? 'bg-good-bg text-good' : 'bg-bad text-surface')}>{r.passed ? <Check size={13} strokeWidth={3} /> : <X size={13} strokeWidth={3} />}</span>
                <span className={cx(!r.passed && 'font-semibold')}>{r.name}<span className="sr-only">{r.passed ? ', passed' : ', failed'}</span></span>
              </li>
            ))}
          </ul>
          <p className="mt-4 min-h-12 max-w-[52ch] text-[0.9375rem] leading-6 text-bad">{failed[0]?.outcome}</p>
        </div>
      </div>
    </section>
  );
}

function OnACall() {
  const call = useMemo<Call>(() => ({ id: 'sample', lineId: '', agentId: '', releaseId: '', version: 3, caller: '', topic: '', startedAt: 0, outcome: 'resolved', ...perform(SCRIPTS.correction, 1) }), []);
  const cut = call.events.find((e) => e.kind === 'agent' && e.heardWords)!;
  const [at, setAt] = useState(cut.end + 2600);
  const said = call.events.filter((e) => e.t <= at).slice(-3);
  return (
    <section id="calls" className="scroll-mt-4 bg-sunken">
      <div className="mx-auto max-w-[76rem] px-5 py-20 sm:px-8 sm:py-28">
        <h2 className="max-w-[24ch] text-[1.75rem] font-semibold leading-tight tracking-[-0.022em] sm:text-[2.25rem]">“Wait, sorry, I actually meant Friday”</h2>
        <p className="mb-8 mt-3 max-w-[60ch] text-[0.9375rem] leading-6 text-ink-2">When a caller cuts in, the agent stops talking, drops the old request and checks again. Drag along the call to see what was said, and what was never done.</p>
        <Tape call={call} at={at} live={false} onSeek={setAt} />
        <ol className="mt-6 min-h-32 max-w-[68ch] space-y-2.5 text-[0.9375rem] leading-6">
          {said.map((e) => (
            <li key={`${e.kind}${e.t}`} className="grid grid-cols-[4rem_minmax(0,1fr)] gap-3">
              <span className="text-ink-3">{{ caller: 'Caller', agent: 'Agent', tool: 'Gateway', system: 'Call' }[e.kind]}</span>
              <span className={cx(e.kind === 'caller' && 'font-medium')}>
                {e.kind === 'tool' ? `${e.outcome === 'ok' ? '' : e.outcome === 'cancelled' ? 'Dropped. ' : ''}${e.detail}.` : e.kind === 'agent' && e.heardWords ? <>{e.text.split(' ').slice(0, e.heardWords).join(' ')} <span className="text-ink-3 line-through">{e.text.split(' ').slice(e.heardWords).join(' ')}</span></> : e.text}
              </span>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

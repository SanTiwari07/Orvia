import { MoreHorizontal, Pause, Trash2 } from 'lucide-react';
import { useState, type ReactNode } from 'react';
import { toast, Toaster } from 'sonner';
import { brand } from '@/brand';
import { Logo } from '@/ui/Logo';
import { Waveform } from '@/ui/Waveform';
import { btn, Button, Empty, Field, IconButton, Menu, Modal, PageHeader, Pick, Segmented, Status, Toggle } from '@/ui/kit';

const COLOURS = ['canvas', 'canvas-soft', 'surface', 'line', 'line-strong', 'ink', 'ink-2', 'ink-3', 'primary', 'primary-active', 'primary-soft', 'violet', 'blue', 'good', 'good-soft', 'bad', 'bad-soft', 'warn', 'warn-soft', 'night'];

const Block = ({ title, children }: { title: string; children: ReactNode }) => (
  <section className="border-t border-line py-8"><h2 className="mb-4 text-xl font-semibold tracking-[-0.02em]">{title}</h2>{children}</section>
);

export default function DesignSystem() {
  const [on, setOn] = useState(true);
  const [tone, setTone] = useState<'warm' | 'calm' | 'brisk'>('warm');
  const [zone, setZone] = useState('ist');
  const [open, setOpen] = useState(false);
  return (
    <main className="wrap py-10">
      <title>Design system</title>
      <Toaster position="bottom-right" />
      <PageHeader title="Design system" lead="Every shared part, for review. This page exists only while developing and is not in the built site." />
      <Block title="Logo">
        <div className="flex flex-wrap items-center gap-8">
          <Logo size={56} />
          <span className="rounded-2xl bg-night px-6 py-4"><Logo onDark size={56} /></span>
          <img src={brand.logo.appIcon} width="56" height="56" alt="App icon" />
          <img src={brand.logo.oneColour} width="20" height="20" alt="One colour" />
        </div>
      </Block>
      <Block title="Colours">
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-5">
          {COLOURS.map((c) => <li key={c} className="panel overflow-hidden"><div className="h-14 border-b border-line" style={{ background: `var(--color-${c})` }} /><p className="px-3 py-2 text-sm">{c}</p></li>)}
        </ul>
      </Block>
      <Block title="Type">
        <p className="hero-title">Always on.</p>
        <p className="section-title mt-4">Section title</p>
        <p className="mt-4 text-3xl font-bold tracking-[-0.035em]">Page title</p>
        <p className="mt-3 text-2xl font-bold tracking-[-0.025em]">Heading</p>
        <p className="mt-3 text-lg text-ink-2">Lead text, for one or two sentences under a title.</p>
        <p className="mt-2">Body text, for most of the app.</p>
        <p className="mt-2 text-sm text-ink-3">Small text, for labels and times.</p>
      </Block>
      <Block title="Buttons">
        <div className="flex flex-wrap items-center gap-3">
          <Button variant="primary">Save changes</Button><Button>Cancel</Button><Button variant="outline">Outline</Button><Button variant="quiet">Quiet</Button><Button variant="danger">Remove agent</Button><Button variant="primary" disabled>Disabled</Button>
          <IconButton label="Pause agent" variant="secondary"><Pause /></IconButton>
          <Menu trigger={<button type="button" aria-label="More" className={btn('quiet', 'btn-icon')}><MoreHorizontal /></button>} items={[{ label: 'Pause', icon: <Pause />, onSelect: () => toast('Paused') }, { label: 'Remove', icon: <Trash2 />, danger: true, onSelect: () => toast('Removed') }]} />
        </div>
      </Block>
      <Block title="Status">
        <div className="flex flex-wrap gap-3"><Status tone="good">Live</Status><Status tone="warn">Needs you</Status><Status tone="bad">Failed</Status><Status tone="plain">Not checked</Status></div>
      </Block>
      <Block title="Forms">
        <div className="grid max-w-3xl gap-5 sm:grid-cols-2">
          <Field label="Business name" htmlFor="name" hint="Callers hear this in the greeting."><input id="name" className="input" defaultValue="Glow Hair Salon" /></Field>
          <Field label="Your phone" htmlFor="phone" error="Add the country code, such as +91."><input id="phone" className="input" aria-invalid defaultValue="98765 43210" /></Field>
          <Field label="Time zone" htmlFor="zone"><Pick id="zone" label="Time zone" value={zone} onChange={setZone} options={[{ value: 'ist', label: 'India time (IST)' }, { value: 'et', label: 'US Eastern' }]} /></Field>
          <div><p className="mb-1.5 text-sm font-medium">Tone</p><Segmented label="Tone" value={tone} onChange={setTone} options={[{ value: 'warm', label: 'Warm' }, { value: 'calm', label: 'Calm' }, { value: 'brisk', label: 'Brisk' }]} /></div>
          <label className="flex items-center gap-3"><Toggle label="Ask before booking" checked={on} onChange={setOn} />Ask before booking</label>
        </div>
      </Block>
      <Block title="Dialog and message">
        <div className="flex gap-3"><Button onClick={() => setOpen(true)}>Open a dialog</Button><Button onClick={() => toast.success('Changes saved')}>Show a message</Button></div>
        <Modal open={open} onOpenChange={setOpen} title="Pause Maya?" description="Maya will stop answering +1 415 555 0100. Callers will hear a message." footer={<><Button onClick={() => setOpen(false)}>Keep answering</Button><Button variant="primary" onClick={() => setOpen(false)}>Pause Maya</Button></>} />
      </Block>
      <Block title="Waveform"><Waveform active={false} read={(i, n) => Math.sin((Math.PI * i) / n) * Math.abs(Math.sin(i * 1.7))} className="h-16 max-w-md" /></Block>
      <Block title="Empty"><Empty title="No calls yet" action={<Button variant="primary">Talk to Maya</Button>}>Calls appear here as soon as Maya answers one.</Empty></Block>
    </main>
  );
}

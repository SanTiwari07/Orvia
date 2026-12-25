import { PhoneOutgoing } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { toast } from 'sonner';
import { api, useLoad, type ApiError } from '@/api';
import { Button, Field, Modal } from '@/ui/kit';

interface About { ready: boolean; from: string; agent: string; minutes: number; india: number; us: number }

/** Twilio rings a phone and the live agent talks. It uses credit, so the price comes before the button. */
export function TestCall() {
  const { data } = useLoad<About>('admin', '/test-call');
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  if (!data) return null;

  async function call(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const to = (e.currentTarget.elements.namedItem('to') as HTMLInputElement).value;
    setBusy(true);
    setError('');
    try {
      await api('admin', '/test-call', { method: 'POST', body: { to, agree: true } });
      setOpen(false);
      toast.success('Twilio is ringing that phone now');
    } catch (problem) {
      setError((problem as ApiError).message);
    }
    setBusy(false);
  }

  return (
    <div className="mt-6 flex flex-wrap items-center justify-between gap-4 rounded-[16px] bg-canvas-soft p-5 sm:px-6">
      <div className="min-w-0 flex-1 basis-64">
        <h2 className="font-semibold">Make a test call</h2>
        <p className="mt-0.5 text-ink-2">{data.ready ? `Your phone rings from ${data.from}, and ${data.agent} talks to you.` : 'This needs Twilio, and a live agent on a Twilio number.'}</p>
      </div>
      {data.ready && <Button variant="primary" onClick={() => { setError(''); setOpen(true); }}><PhoneOutgoing />Make a test call</Button>}
      <Modal open={open} onOpenChange={setOpen} title="Make a test call"
        description={`This uses Twilio credit: about $${data.india.toFixed(2)} a minute to an Indian mobile, or $${data.us.toFixed(2)} to a US number. It ends by itself after ${data.minutes} minutes.`}
        footer={<><Button onClick={() => setOpen(false)}>Cancel</Button><Button type="submit" form="test-call" variant="primary" aria-disabled={busy}>Use credit and call</Button></>}>
        <form id="test-call" onSubmit={call} noValidate>
          <Field label="Phone to ring" htmlFor="to" error={error} hint="On a trial account, Twilio only rings phones you have verified there.">
            <input id="to" name="to" type="tel" autoComplete="tel" autoFocus maxLength={30} aria-invalid={!!error} className="input" />
          </Field>
        </form>
      </Modal>
    </div>
  );
}

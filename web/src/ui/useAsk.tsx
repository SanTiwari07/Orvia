import { useState, type FormEvent } from 'react';
import type { ApiError } from '@/api';
import { Button, Field, Modal } from './kit';

interface Ask {
  title: string;
  text: string;
  button: string;
  danger?: boolean;
  /** Set when the person must write something first. It is kept in the history. */
  label?: string;
  hint?: string;
  run: (words: string) => Promise<unknown>;
}

/** One question before something important happens. `ask` opens it, and `dialog` goes anywhere on the page. */
export function useAsk() {
  const [question, setQuestion] = useState<Ask>();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const ask = (q: Ask) => { setQuestion(q); setError(''); setBusy(false); setOpen(true); };

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || !question) return;
    const box = e.currentTarget.elements.namedItem('reason') as HTMLTextAreaElement | null;
    setBusy(true);
    setError('');
    try {
      await question.run(box?.value ?? '');
      setOpen(false);
    } catch (e) {
      setError((e as ApiError).message);
      box?.focus();
    }
    setBusy(false);
  }

  const dialog = question && (
    <Modal open={open} onOpenChange={setOpen} title={question.title} description={question.text}
      footer={<><Button onClick={() => setOpen(false)}>Cancel</Button><Button type="submit" form="ask" variant={question.danger ? 'danger' : 'primary'} aria-disabled={busy}>{question.button}</Button></>}>
      <form id="ask" onSubmit={submit} noValidate>
        {question.label
          ? <Field label={question.label} htmlFor="reason" error={error} hint={question.hint}><textarea id="reason" name="reason" rows={3} maxLength={300} autoFocus aria-invalid={!!error} className="input" /></Field>
          : error && <p role="alert" className="text-bad">{error}</p>}
      </form>
    </Modal>
  );
  return { ask, dialog };
}

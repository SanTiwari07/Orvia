import { Plus, X } from 'lucide-react';
import { AnimatePresence } from 'motion/react';
import * as m from 'motion/react-m';
import { useId, useState, type ReactNode } from 'react';
import { Button, IconButton, cx } from '@/ui/kit';
import { DAYS, type Hours, type Service } from '../agent';

export const Part = ({ title, lead, children, className }: { title: string; lead?: ReactNode; children: ReactNode; className?: string }) => (
  <section className={cx('border-t border-line py-6 first:border-0 first:pt-0', className)}>
    <h3 className="text-lg font-semibold tracking-[-0.01em]">{title}</h3>
    {lead && <p className="mt-0.5 max-w-[60ch] text-ink-2">{lead}</p>}
    <div className="mt-4">{children}</div>
  </section>
);

/** A list of short lines the owner can change, remove and add to. */
export function Lines({ items, onChange, label, add, placeholder, most = 200, empty }: { items: string[]; onChange: (items: string[]) => void; label: string; add: string; placeholder: string; most?: number; empty?: string }) {
  const [text, setText] = useState('');
  const id = useId();
  const put = () => { const t = text.trim(); if (t && !items.includes(t)) onChange([...items, t]); setText(''); };
  return (
    <div>
      {items.length === 0 && empty && <p className="mb-3 text-ink-2">{empty}</p>}
      <ul className="space-y-2">
        <AnimatePresence initial={false}>
          {items.map((item, i) => (
            <m.li key={`${i}-${items.length}`} initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-2">
              <input aria-label={`${label} ${i + 1}`} defaultValue={item} maxLength={most} onBlur={(e) => { const t = e.target.value.trim(); if (t !== item) onChange(t ? items.map((x, k) => (k === i ? t : x)) : items.filter((_, k) => k !== i)); }} className="input" />
              <IconButton label={`Remove ${label.toLowerCase()} ${i + 1}`} onClick={() => onChange(items.filter((_, k) => k !== i))}><X /></IconButton>
            </m.li>
          ))}
        </AnimatePresence>
      </ul>
      <form onSubmit={(e) => { e.preventDefault(); put(); }} className="mt-2 flex gap-2">
        <label htmlFor={id} className="sr-only">{add}</label>
        <input id={id} value={text} onChange={(e) => setText(e.target.value)} maxLength={most} placeholder={placeholder} className="input" />
        <Button type="submit" disabled={!text.trim()}><Plus />Add</Button>
      </form>
    </div>
  );
}

const USUAL: [string, string] = ['10:00:00', '20:00:00'];

/** One row for each day. The boxes stay in place when a day is closed, so nothing moves. */
export function OpeningHours({ hours, onChange }: { hours: Hours | null; onChange: (h: Hours | null) => void }) {
  const now: Hours = hours ?? Object.fromEntries(DAYS.map((_, d) => [d, null]));
  const usual = Object.values(now).find(Boolean) ?? USUAL;
  const set = (d: number, v: [string, string] | null) => { const next = { ...now, [d]: v }; onChange(Object.values(next).some(Boolean) ? next : null); };
  return (
    <ul className="panel divide-y divide-line">
      {DAYS.map((day, d) => {
        const open = now[d];
        return (
          <li key={day} className="flex min-h-15 flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2">
            <label className="flex min-h-11 w-36 cursor-pointer items-center gap-3 font-medium"><input type="checkbox" checked={!!open} onChange={(e) => set(d, e.target.checked ? usual : null)} className="size-4.5 accent-primary" />{day}</label>
            {open ? (
              <span className="flex items-center gap-2 max-sm:w-full">
                <input type="time" aria-label={`${day}, opens`} value={open[0].slice(0, 5)} onChange={(e) => e.target.value && set(d, [`${e.target.value}:00`, open[1]])} className="input sm:w-36! max-sm:min-w-0 max-sm:flex-1 max-sm:px-3!" />
                <span className="text-ink-2">to</span>
                <input type="time" aria-label={`${day}, closes`} value={open[1].slice(0, 5)} onChange={(e) => e.target.value && set(d, [open[0], `${e.target.value}:00`])} className="input sm:w-36! max-sm:min-w-0 max-sm:flex-1 max-sm:px-3!" />
              </span>
            ) : <span className="text-ink-3">Closed</span>}
          </li>
        );
      })}
    </ul>
  );
}

export function Services({ items, onChange }: { items: Service[]; onChange: (s: Service[]) => void }) {
  const set = (i: number, change: Partial<Service>) => onChange(items.map((s, k) => (k === i ? { ...s, ...change } : s)));
  return (
    <div>
      {items.length > 0 && (
        <div aria-hidden className="mb-1.5 grid grid-cols-[minmax(0,1fr)_6rem_6.5rem_2.75rem] gap-2 text-sm text-ink-3 max-sm:hidden"><span>Service</span><span>Minutes</span><span>Price</span></div>
      )}
      <ul className="space-y-2 max-sm:space-y-4">
        {items.map((s, i) => (
          <li key={i} className="grid grid-cols-[minmax(0,1fr)_6rem_6.5rem_2.75rem] items-end gap-2 max-sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_2.75rem]">
            <input aria-label={`Service ${i + 1}, name`} value={s.name} maxLength={60} placeholder="Haircut" onChange={(e) => set(i, { name: e.target.value })} className="input max-sm:col-span-3" />
            <span><span aria-hidden className="mb-1 block text-sm text-ink-3 sm:hidden">Minutes</span><input aria-label={`${s.name || `Service ${i + 1}`}, minutes`} type="number" min={5} max={480} step={5} value={s.minutes || ''} onChange={(e) => set(i, { minutes: Number(e.target.value) })} className="input tabular-nums" /></span>
            <span><span aria-hidden className="mb-1 block text-sm text-ink-3 sm:hidden">Price</span><input aria-label={`${s.name || `Service ${i + 1}`}, price`} type="number" min={0} value={s.price ?? ''} placeholder="No price" onChange={(e) => set(i, { price: e.target.value === '' ? null : Number(e.target.value) })} className="input tabular-nums" /></span>
            <IconButton label={`Remove ${s.name || `service ${i + 1}`}`} onClick={() => onChange(items.filter((_, k) => k !== i))}><X /></IconButton>
          </li>
        ))}
      </ul>
      <Button className="mt-3" onClick={() => onChange([...items, { name: '', minutes: 30, price: null }])}><Plus />Add a service</Button>
    </div>
  );
}

/** A choice shown as a row with its own explanation. */
export function Choice({ checked, onChange, title, children, type = 'checkbox', name, disabled }: { checked: boolean; onChange: (b: boolean) => void; title: string; children?: ReactNode; type?: 'checkbox' | 'radio'; name?: string; disabled?: boolean }) {
  const id = useId();
  return (
    <label className={cx('flex cursor-pointer items-start gap-3 rounded-[14px] border p-4 transition-colors duration-200', checked ? 'border-primary bg-primary-soft/45' : 'border-line bg-surface hover:border-line-strong', disabled && 'cursor-default!')}>
      <input type={type} name={name} checked={checked} disabled={disabled} aria-labelledby={`${id}t`} aria-describedby={children ? `${id}d` : undefined} onChange={(e) => onChange(e.target.checked)} className="mt-1 size-4.5 shrink-0 accent-primary" />
      <span className="min-w-0"><span id={`${id}t`} className="block font-semibold">{title}</span>{children && <span id={`${id}d`} className="mt-0.5 block text-ink-2">{children}</span>}</span>
    </label>
  );
}

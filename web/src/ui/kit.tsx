import { Dialog as D, DropdownMenu as M, Select as S, Switch as Sw, Tooltip as T } from 'radix-ui';
import { Check, ChevronDown, CircleAlert, CircleCheck, CircleDashed, CircleX, X } from 'lucide-react';
import { useEffect, useState, type ButtonHTMLAttributes, type ReactNode } from 'react';
import type { CordColor } from '@/domain/types';

export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(' ');

type Variant = 'primary' | 'secondary' | 'quiet' | 'danger' | 'panel' | 'lamp';
export const btn = (v: Variant = 'secondary', extra = '') => `btn btn-${v} ${extra}`;

export function Button({ variant = 'secondary', className, ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return <button type="button" {...p} className={btn(variant, className)} />;
}

export function IconButton({ label, variant = 'quiet', className, ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { label: string; variant?: Variant }) {
  return (
    <Tip text={label}>
      <button type="button" aria-label={label} {...p} className={btn(variant, `btn-icon ${className ?? ''}`)} />
    </Tip>
  );
}

export function Tip({ text, children }: { text: ReactNode; children: ReactNode }) {
  return (
    <T.Root>
      <T.Trigger asChild>{children}</T.Trigger>
      <T.Portal>
        <T.Content sideOffset={6} collisionPadding={8} className="pop z-50 max-w-64 rounded-md bg-panel px-2.5 py-1.5 text-xs text-panel-ink shadow-2">
          {text}
        </T.Content>
      </T.Portal>
    </T.Root>
  );
}

/** An agent’s cord colour, drawn as a plug. Used wherever an agent is named. */
export function Plug({ cord, size = 16, className }: { cord: CordColor; size?: number; className?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" aria-hidden className={cx('shrink-0', className)}>
      <circle cx="8" cy="8" r="7" fill={`var(--cord-${cord})`} />
      <circle cx="8" cy="8" r="2.6" fill="var(--panel)" />
    </svg>
  );
}

export type Tone = 'good' | 'bad' | 'warn' | 'plain';
const TONE_ICON = { good: CircleCheck, bad: CircleX, warn: CircleAlert, plain: CircleDashed };
export function Status({ tone, children, className }: { tone: Tone; children: ReactNode; className?: string }) {
  const Icon = TONE_ICON[tone];
  return (
    <span className={cx('inline-flex items-center gap-1.5 whitespace-nowrap text-sm font-medium', { good: 'text-good', bad: 'text-bad', warn: 'text-warn', plain: 'text-ink-2' }[tone], className)}>
      <Icon size={14} strokeWidth={2.25} aria-hidden />
      {children}
    </span>
  );
}

export function PageHeader({ title, children, lead }: { title: ReactNode; children?: ReactNode; lead?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-start justify-between gap-x-6 gap-y-3">
      <div className="min-w-0">
        <h1 className="text-2xl font-semibold tracking-[-0.015em]">{title}</h1>
        {lead && <p className="mt-1 max-w-[62ch] text-ink-2">{lead}</p>}
      </div>
      {children && <div className="flex flex-wrap items-center gap-2">{children}</div>}
    </header>
  );
}

export function Empty({ title, children, action }: { title: string; children: ReactNode; action?: ReactNode }) {
  return (
    <div className="sheet-surface flex flex-col items-start gap-1 px-6 py-10 sm:px-10">
      <h2 className="text-lg font-semibold">{title}</h2>
      <p className="max-w-[56ch] text-ink-2">{children}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function Field({ label, hint, error, htmlFor, children, className }: { label: string; hint?: ReactNode; error?: string; htmlFor?: string; children: ReactNode; className?: string }) {
  return (
    <div className={className}>
      <label htmlFor={htmlFor} className="mb-1.5 block text-sm font-medium">{label}</label>
      {children}
      {error ? <p role="alert" className="mt-1.5 text-sm text-bad">{error}</p> : hint && <p className="mt-1.5 text-sm text-ink-3">{hint}</p>}
    </div>
  );
}

export function Toggle({ checked, onChange, label, disabled }: { checked: boolean; onChange: (b: boolean) => void; label: string; disabled?: boolean }) {
  return (
    <Sw.Root checked={checked} onCheckedChange={onChange} aria-label={label} disabled={disabled} className="relative h-5 w-9 shrink-0 rounded-full bg-line-strong transition-colors duration-150 after:absolute after:-inset-3 disabled:opacity-50 data-[state=checked]:bg-primary">
      <Sw.Thumb className="block size-4 translate-x-0.5 rounded-full bg-surface shadow-1 transition-transform duration-150 ease-out data-[state=checked]:translate-x-[18px]" />
    </Sw.Root>
  );
}

export function Pick<V extends string>({ value, onChange, options, label, id, className }: { value: V; onChange: (v: V) => void; options: { value: V; label: ReactNode }[]; label: string; id?: string; className?: string }) {
  return (
    <S.Root value={value} onValueChange={(v) => onChange(v as V)}>
      <S.Trigger id={id} aria-label={label} className={cx('input flex items-center justify-between gap-2 text-left', className)}>
        <span className="min-w-0 truncate"><S.Value /></span>
        <S.Icon><ChevronDown size={15} className="text-ink-3" /></S.Icon>
      </S.Trigger>
      <S.Portal>
        <S.Content position="popper" sideOffset={4} collisionPadding={8} className="pop z-50 max-h-[min(22rem,var(--radix-select-content-available-height))] min-w-[var(--radix-select-trigger-width)] overflow-hidden rounded-lg border border-line bg-surface p-1 shadow-2">
          <S.Viewport>
            {options.map((o) => (
              <S.Item key={o.value} value={o.value} className="flex cursor-default items-center justify-between gap-4 rounded-md px-2.5 py-1.5 outline-none data-[highlighted]:bg-sunken pointer-coarse:py-2.5">
                <S.ItemText>{o.label}</S.ItemText>
                <S.ItemIndicator><Check size={14} /></S.ItemIndicator>
              </S.Item>
            ))}
          </S.Viewport>
        </S.Content>
      </S.Portal>
    </S.Root>
  );
}

export function Segmented<V extends string>({ value, onChange, options, label }: { value: V; onChange: (v: V) => void; options: { value: V; label: ReactNode }[]; label: string }) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex max-w-full overflow-x-auto rounded-lg border border-line bg-sunken p-0.5">
      {options.map((o) => (
        <button key={o.value} type="button" role="radio" aria-checked={value === o.value} onClick={() => onChange(o.value)} className={cx('whitespace-nowrap rounded-md px-3 py-1 text-sm font-medium transition-colors duration-150 pointer-coarse:py-2', value === o.value ? 'bg-surface text-ink shadow-1' : 'text-ink-2 hover:text-ink')}>
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function Modal({ open, onOpenChange, title, description, children, footer, wide }: { open: boolean; onOpenChange: (b: boolean) => void; title: string; description?: ReactNode; children?: ReactNode; footer?: ReactNode; wide?: boolean }) {
  return (
    <D.Root open={open} onOpenChange={onOpenChange}>
      <D.Portal>
        <D.Overlay className="overlay fixed inset-0 z-40 bg-[oklch(0.16_0.03_215/0.5)]" />
        <D.Content {...(description ? {} : { 'aria-describedby': undefined })} className={cx('modal fixed left-1/2 top-1/2 z-50 flex max-h-[88dvh] w-[calc(100vw-2rem)] -translate-x-1/2 -translate-y-1/2 flex-col rounded-xl border border-line bg-surface shadow-2 outline-none', wide ? 'max-w-2xl' : 'max-w-lg')}>
          <div className="flex items-start justify-between gap-4 px-5 pt-4">
            <div>
              <D.Title className="text-lg font-semibold">{title}</D.Title>
              {description && <D.Description className="mt-0.5 text-ink-2">{description}</D.Description>}
            </div>
            <D.Close aria-label="Close" className="btn btn-quiet btn-icon -mr-2 -mt-1"><X /></D.Close>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">{children}</div>
          {footer && <div className="flex flex-wrap justify-end gap-2 border-t border-line px-5 py-3">{footer}</div>}
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}

export function Menu({ trigger, items }: { trigger: ReactNode; items: { label: string; icon?: ReactNode; onSelect: () => void; danger?: boolean; disabled?: boolean }[] }) {
  return (
    <M.Root>
      <M.Trigger asChild>{trigger}</M.Trigger>
      <M.Portal>
        <M.Content align="end" sideOffset={4} collisionPadding={8} className="pop z-50 min-w-48 rounded-lg border border-line bg-surface p-1 shadow-2">
          {items.map((i) => (
            <M.Item key={i.label} disabled={i.disabled} onSelect={i.onSelect} className={cx('flex cursor-default items-center gap-2.5 rounded-md px-2.5 py-1.5 outline-none data-[disabled]:opacity-45 data-[highlighted]:bg-sunken pointer-coarse:py-2.5 [&_svg]:size-[15px]', i.danger && 'text-bad')}>
              {i.icon}
              {i.label}
            </M.Item>
          ))}
        </M.Content>
      </M.Portal>
    </M.Root>
  );
}

/** Shared clock. Screens showing elapsed time use one tick instead of many timers. */
export function useNow(ms = 1000): number {
  const [now, set] = useState(Date.now());
  useEffect(() => {
    const id = setInterval(() => set(Date.now()), ms);
    return () => clearInterval(id);
  }, [ms]);
  return now;
}

export function ago(t: number, now = Date.now()): string {
  const s = Math.max(0, Math.round((now - t) / 1000));
  if (s < 45) return 'just now';
  const m = Math.round(s / 60);
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 24) return h === 1 ? '1 hour ago' : `${h} hours ago`;
  const d = Math.round(h / 24);
  return d === 1 ? 'yesterday' : `${d} days ago`;
}
export const when = (t: number) => new Date(t).toLocaleString(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
export const clock = (ms: number) => { const s = Math.max(0, Math.floor(ms / 1000)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
export const secs = (ms: number) => `${(ms / 1000).toFixed(1)} s`;
export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

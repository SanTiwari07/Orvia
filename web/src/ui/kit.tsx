import { Dialog as D, DropdownMenu as M, RadioGroup as R, Select as S, Switch as Sw, Tooltip as T } from 'radix-ui';
import { Check, ChevronDown, CircleAlert, CircleCheck, CircleDashed, CircleX, X } from 'lucide-react';
import { AnimatePresence } from 'motion/react';
import * as m from 'motion/react-m';
import { useId, type ButtonHTMLAttributes, type ComponentProps, type ReactNode } from 'react';
import { leave, standard } from './motion';

export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(' ');

type Variant = 'primary' | 'secondary' | 'outline' | 'quiet' | 'danger' | 'light';
export const btn = (v: Variant = 'secondary', extra = '') => `btn btn-${v} ${extra}`;

export function Button({ variant = 'secondary', className, ...p }: ComponentProps<'button'> & { variant?: Variant }) {
  return <button type="button" {...p} className={btn(variant, className)} />;
}

/** A button's words while it works. The space always fits the longer ones, so the button keeps its size. */
export const Working = ({ busy, doing, children }: { busy: boolean; doing: string; children: ReactNode }) => (
  <span className="grid justify-items-center *:col-start-1 *:row-start-1 *:transition-opacity *:duration-150">
    <span className={busy ? 'invisible opacity-0' : undefined}>{children}</span>
    <span className={busy ? undefined : 'invisible opacity-0'}>{doing}</span>
  </span>
);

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
        <T.Content sideOffset={6} collisionPadding={8} className="pop z-50 max-w-64 rounded-lg bg-ink px-3 py-1.5 text-sm text-white shadow-2">
          {text}
        </T.Content>
      </T.Portal>
    </T.Root>
  );
}

export type Tone = 'good' | 'bad' | 'warn' | 'plain';
const TONE_ICON = { good: CircleCheck, bad: CircleX, warn: CircleAlert, plain: CircleDashed };
/** When it changes, the old state fades out and the new one fades in. */
export function Status({ tone, children, className }: { tone: Tone; children: ReactNode; className?: string }) {
  const Icon = TONE_ICON[tone];
  return (
    <AnimatePresence mode="wait" initial={false}>
    <m.span key={`${tone} ${children}`} initial={{ opacity: 0, scale: 0.94 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, transition: leave }} className={cx('inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-1 text-sm font-medium', { good: 'bg-good-soft text-good', bad: 'bg-bad-soft text-bad', warn: 'bg-warn-soft text-warn', plain: 'bg-canvas-soft text-ink-2' }[tone], className)}>
      <Icon size={14} strokeWidth={2.25} aria-hidden />
      {children}
    </m.span>
    </AnimatePresence>
  );
}

export function PageHeader({ title, children, lead }: { title: ReactNode; children?: ReactNode; lead?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-start justify-between gap-x-6 gap-y-3">
      <div className="min-w-0">
        <h1 className="text-2xl font-bold tracking-[-0.025em]">{title}</h1>
        {lead && <p className="mt-1 max-w-[62ch] text-ink-2">{lead}</p>}
      </div>
      {children && <div className="flex flex-wrap items-center gap-2">{children}</div>}
    </header>
  );
}

export function Empty({ title, children, action }: { title: string; children: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-start gap-1 rounded-[22px] bg-canvas-soft p-8 sm:p-12">
      <h2 className="text-lg font-semibold tracking-[-0.01em]">{title}</h2>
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
      {error ? <m.p role="alert" initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} className="mt-1.5 text-sm text-bad">{error}</m.p> : hint && <p className="mt-1.5 text-sm text-ink-3">{hint}</p>}
    </div>
  );
}

export function Toggle({ checked, onChange, label, disabled }: { checked: boolean; onChange: (b: boolean) => void; label: string; disabled?: boolean }) {
  return (
    <Sw.Root checked={checked} onCheckedChange={onChange} aria-label={label} disabled={disabled} className="relative h-6 w-11 shrink-0 rounded-full bg-line-strong transition-colors duration-200 after:absolute after:-inset-2.5 disabled:opacity-50 data-[state=checked]:bg-primary">
      <Sw.Thumb className="block size-5 translate-x-0.5 rounded-full bg-surface transition-transform duration-200 ease-standard data-[state=checked]:translate-x-[22px]" />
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
        <S.Content position="popper" sideOffset={4} collisionPadding={8} className="pop z-50 max-h-[min(22rem,var(--radix-select-content-available-height))] min-w-[var(--radix-select-trigger-width)] overflow-hidden rounded-xl border border-line bg-surface p-1.5 shadow-2">
          <S.Viewport>
            {options.map((o) => (
              <S.Item key={o.value} value={o.value} className="flex cursor-default items-center justify-between gap-4 rounded-lg px-3 py-2 outline-none data-[highlighted]:bg-primary-soft pointer-coarse:py-3">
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
  const thumb = useId();
  return (
    <R.Root value={value} onValueChange={(v) => onChange(v as V)} orientation="horizontal" aria-label={label} className="inline-flex max-w-full rounded-full bg-canvas-soft p-1 ring-1 ring-inset ring-line">
      {options.map((o) => (
        <R.Item key={o.value} value={o.value} className={cx('relative min-h-9 whitespace-nowrap rounded-full px-4 text-sm font-semibold transition-colors duration-200 pointer-coarse:min-h-11', value === o.value ? 'text-ink' : 'text-ink-2 hover:text-ink')}>
          {value === o.value && <m.span aria-hidden layoutId={thumb} layoutDependency={value} transition={standard} style={{ borderRadius: 999 }} className="absolute inset-0 bg-surface shadow-1" />}
          <span className="relative">{o.label}</span>
        </R.Item>
      ))}
    </R.Root>
  );
}

export function Modal({ open, onOpenChange, title, description, children, footer, wide }: { open: boolean; onOpenChange: (b: boolean) => void; title: string; description?: ReactNode; children?: ReactNode; footer?: ReactNode; wide?: boolean }) {
  return (
    <D.Root open={open} onOpenChange={onOpenChange}>
      <D.Portal>
        <D.Overlay className="overlay fixed inset-0 z-40 bg-ink/50" />
        <D.Content {...(description ? {} : { 'aria-describedby': undefined })} className={cx('modal fixed left-1/2 top-1/2 z-50 flex max-h-[88dvh] w-[calc(100vw-2rem)] -translate-x-1/2 -translate-y-1/2 flex-col rounded-[22px] border border-line bg-surface shadow-2 outline-none', wide ? 'max-w-2xl' : 'max-w-lg')}>
          <div className="flex items-start justify-between gap-4 px-6 pt-5">
            <div>
              <D.Title className="text-lg font-semibold tracking-[-0.01em]">{title}</D.Title>
              {description && <D.Description className="mt-0.5 text-ink-2">{description}</D.Description>}
            </div>
            <D.Close aria-label="Close" className="btn btn-quiet btn-icon -mr-2 -mt-1"><X /></D.Close>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto px-6 py-4">{children}</div>
          {footer && <div className="flex flex-wrap justify-end gap-2 border-t border-line px-6 py-4">{footer}</div>}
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
        <M.Content align="end" sideOffset={4} collisionPadding={8} className="pop z-50 min-w-48 rounded-xl border border-line bg-surface p-1.5 shadow-2">
          {items.map((i) => (
            <M.Item key={i.label} disabled={i.disabled} onSelect={i.onSelect} className={cx('flex cursor-default items-center gap-2.5 rounded-lg px-3 py-2 outline-none data-[disabled]:opacity-45 data-[highlighted]:bg-primary-soft pointer-coarse:py-3 [&_svg]:size-[15px]', i.danger && 'text-bad')}>
              {i.icon}
              {i.label}
            </M.Item>
          ))}
        </M.Content>
      </M.Portal>
    </M.Root>
  );
}

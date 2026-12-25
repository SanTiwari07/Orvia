import type { ReactNode } from 'react';

/** One subject in Settings: what it is on the left, the fields on the right. */
export const Group = ({ title, text, children }: { title: string; text: string; children: ReactNode }) => (
  <section className="grid gap-x-16 gap-y-5 py-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">
    <div>
      <h2 className="text-lg font-semibold tracking-[-0.01em]">{title}</h2>
      <p className="mt-1 max-w-[42ch] text-ink-2">{text}</p>
    </div>
    <div className="grid max-w-[27rem] gap-5">{children}</div>
  </section>
);

import { Link } from 'react-router';
import { btn } from '@/ui/kit';

export function NotFound({ what = 'page' }: { what?: string }) {
  return (
    <div className="mx-auto flex min-h-[50dvh] max-w-lg flex-col items-start justify-center gap-2 px-4">
      <h1 className="text-2xl font-semibold">This {what} isn’t connected</h1>
      <p className="text-ink-2">It may have been removed, or the address has a typo.</p>
      <Link to="/app" className={btn('primary', 'mt-4')}>Go to overview</Link>
    </div>
  );
}

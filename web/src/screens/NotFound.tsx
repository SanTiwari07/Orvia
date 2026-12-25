import { Link } from 'react-router';
import { Logo } from '@/ui/Logo';
import { btn } from '@/ui/kit';
import { Arrive } from '@/ui/motion';

export function NotFound() {
  return (
    <main className="grid min-h-dvh place-content-center px-6">
      <title>Page not found</title>
      <Arrive rise={10} className="grid justify-items-start gap-3">
      <Logo />
      <h1 className="mt-6 text-3xl font-bold tracking-[-0.035em]">There’s no page here</h1>
      <p className="max-w-[44ch] text-lg text-ink-2">The address may be mistyped, or the page has moved.</p>
      <Link to="/" className={btn('primary', 'btn-lg mt-4')}>Go to the home page</Link>
      </Arrive>
    </main>
  );
}

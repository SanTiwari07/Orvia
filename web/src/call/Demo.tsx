import { useNavigate } from 'react-router';
import { useLoad } from '@/api';
import { brand } from '@/brand';
import { NotFound } from '@/screens/NotFound';
import { LoadError } from '@/ui/Shell';
import { CallScreen } from './CallScreen';

type Room = { open: false } | { open: true; agent: string; role: string; business: string; practice: boolean; voice: string };

/** "Talk to it yourself": a call without signing in. The server keeps it switched off, and then this page does not exist. */
export default function Demo() {
  const room = useLoad<Room>('owner', '/demo');
  const navigate = useNavigate();
  if (room.error) return <main className="grid min-h-dvh place-content-center px-6"><title>{brand.name}</title><LoadError message={room.error} retry={room.reload} /></main>;
  if (!room.data) return null;
  if (!room.data.open) return <NotFound />;
  const { agent, role, business, practice, voice } = room.data;
  return (
    <main>
      <title>{`Talk to ${agent}, ${brand.name}`}</title>
      <CallScreen agent={{ name: agent, role: `${role}, ${business}`, number: null }} line={{ path: '/demo' }} preview={{ open: true, why: '', practice, voice }} close={() => navigate('/')} />
    </main>
  );
}

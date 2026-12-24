import { Navigate, Route, Routes } from 'react-router';
import { Shell } from './Shell';
import { Overview } from '@/screens/Overview';
import { Agents } from '@/screens/Agents';
import { AgentLayout } from '@/screens/agent/AgentLayout';
import { Setup } from '@/screens/agent/Setup';
import { TryIt } from '@/screens/agent/TryIt';
import { Gate } from '@/screens/agent/Gate';
import { Releases } from '@/screens/agent/Releases';
import { NewAgent } from '@/screens/NewAgent';
import { Numbers } from '@/screens/Numbers';
import { Calls } from '@/screens/Calls';
import { CallDetail } from '@/screens/CallDetail';
import { Handoffs } from '@/screens/Handoffs';
import { Tools } from '@/screens/Tools';
import { Settings } from '@/screens/Settings';
import { NotFound } from '@/screens/NotFound';

/** Everything under /app. Loaded on demand so the landing page stays light. */
export default function Workspace() {
  return (
    <Routes>
      <Route element={<Shell />}>
        <Route index element={<Overview />} />
        <Route path="agents" element={<Agents />} />
        <Route path="agents/new" element={<NewAgent />} />
        <Route path="agents/:agentId" element={<AgentLayout />}>
          <Route index element={<Navigate to="setup" replace />} />
          <Route path="setup" element={<Setup />} />
          <Route path="try" element={<TryIt />} />
          <Route path="gate" element={<Gate />} />
          <Route path="releases" element={<Releases />} />
        </Route>
        <Route path="numbers" element={<Numbers />} />
        <Route path="calls" element={<Calls />} />
        <Route path="calls/:callId" element={<CallDetail />} />
        <Route path="handoffs" element={<Handoffs />} />
        <Route path="handoffs/:handoffId" element={<Handoffs />} />
        <Route path="tools" element={<Tools />} />
        <Route path="settings" element={<Settings />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}

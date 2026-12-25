import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router';

export type Area = 'owner' | 'admin';
export const signInPath = { owner: '/sign-in', admin: '/admin/sign-in' };
export const homePath = { owner: '/settings', admin: '/admin' };
const base = { owner: '/api', admin: '/admin/api' };

/** What went wrong, in words the person can act on. `fields` names the form fields to fix. */
export class ApiError extends Error {
  /** `problems` quotes the words of a job that our rules do not allow. */
  constructor(message: string, readonly status: number, readonly fields: Record<string, string> = {}, readonly problems?: { said: string; why: string }[]) { super(message); }
}

export async function api<T>(area: Area, path: string, { method = 'GET', body }: { method?: 'GET' | 'POST' | 'PUT'; body?: unknown } = {}): Promise<T> {
  let answer: Response;
  try {
    answer = await fetch(base[area] + path, { method, ...(body !== undefined && { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }) });
  } catch {
    throw new ApiError('The server can’t be reached. Check your connection, then try again.', 0);
  }
  if (answer.status === 204) return undefined as T;
  const data = await answer.json().catch(() => null);
  if (!answer.ok || data === null) throw new ApiError(data?.message ?? 'The server isn’t answering properly. Try again in a minute.', answer.status, data?.fields, data?.problems);
  return data as T;
}

/** Loads something for a page, and goes to sign-in when the session has ended. */
export function useLoad<T>(area: Area, path: string) {
  const navigate = useNavigate();
  const [state, set] = useState<{ data?: T; error?: string }>({});
  const load = useCallback(() => {
    let current = true;
    set((s) => ({ data: s.data }));
    api<T>(area, path).then(
      (data) => { if (current) set({ data }); },
      (e: ApiError) => { if (!current) return; if (e.status === 401) navigate(signInPath[area], { replace: true }); else set({ error: e.message }); },
    );
    return () => { current = false; };
  }, [area, path, navigate]);
  useEffect(load, [load]);
  return { ...state, reload: load };
}

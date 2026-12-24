import { create } from 'zustand';

export type Theme = 'system' | 'light' | 'dark';
const media = matchMedia('(prefers-color-scheme: dark)');
const apply = (t: Theme) => document.documentElement.classList.toggle('dark', t === 'dark' || (t === 'system' && media.matches));

export const useTheme = create<{ theme: Theme; setTheme: (t: Theme) => void }>((set) => ({
  theme: (localStorage.getItem('switchboard-theme') as Theme) || 'system',
  setTheme: (theme) => { localStorage.setItem('switchboard-theme', theme); apply(theme); set({ theme }); },
}));
media.addEventListener('change', () => apply(useTheme.getState().theme));

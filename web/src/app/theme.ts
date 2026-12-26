import { useSyncExternalStore } from 'react';

export type Theme = 'light' | 'dark' | 'system';

const listeners = new Set<() => void>();
const media = window.matchMedia('(prefers-color-scheme: dark)');

function stored(): Theme {
  return (localStorage.getItem('theme') as Theme | null) ?? 'system';
}

function isDark() {
  const theme = stored();
  return theme === 'dark' || (theme === 'system' && media.matches);
}

export function applyTheme() {
  document.documentElement.classList.toggle('dark', isDark());
  listeners.forEach((notify) => notify());
}

media.addEventListener('change', applyTheme);

function subscribe(notify: () => void) {
  listeners.add(notify);
  return () => listeners.delete(notify);
}

export function useTheme() {
  const theme = useSyncExternalStore(subscribe, stored);
  const dark = useSyncExternalStore(subscribe, isDark);
  return {
    theme,
    dark,
    setTheme(next: Theme) {
      localStorage.setItem('theme', next);
      applyTheme();
    },
  };
}

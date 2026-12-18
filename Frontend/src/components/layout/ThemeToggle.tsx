'use client';
import { useSyncExternalStore } from 'react';

// Light/dark theme. By default the site follows the device (globals.css, prefers-color-scheme).
// The header toggle can pin "light" or "dark": saved in localStorage, applied as <html data-theme>.
type Theme = 'light' | 'dark';
const THEME_STORAGE_KEY = 'mas-theme';
const DARK_QUERY = '(prefers-color-scheme: dark)';

// Runs in <head> before the first paint, so a saved choice never flashes the other theme first.
// Storage can be blocked (private mode, strict settings), hence the try.
const INIT = `(function(){try{var t=localStorage.getItem(${JSON.stringify(THEME_STORAGE_KEY)});if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}})()`;

/** Put inside <head> of each root layout, with suppressHydrationWarning on <html>. */
export function ThemeScript() {
  return <script dangerouslySetInnerHTML={{ __html: INIT }} suppressHydrationWarning />;
}

// The theme in effect: a saved choice (<html data-theme>) wins, otherwise the device setting.
function currentTheme(): Theme {
  const pinned = document.documentElement.dataset.theme;
  if (pinned === 'light' || pinned === 'dark') return pinned;
  return window.matchMedia(DARK_QUERY).matches ? 'dark' : 'light';
}

// Re-render when the device setting changes or another tab/toggle pins a theme.
function subscribe(onChange: () => void) {
  const media = window.matchMedia(DARK_QUERY);
  media.addEventListener('change', onChange);
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  const onStorage = (e: StorageEvent) => {
    if (e.key !== THEME_STORAGE_KEY) return;
    if (e.newValue === 'light' || e.newValue === 'dark') document.documentElement.dataset.theme = e.newValue;
    else delete document.documentElement.dataset.theme;
  };
  window.addEventListener('storage', onStorage);
  return () => {
    media.removeEventListener('change', onChange);
    observer.disconnect();
    window.removeEventListener('storage', onStorage);
  };
}

type Labels = { toDark: string; toLight: string };
const EN: Labels = { toDark: 'Switch to dark theme', toLight: 'Switch to light theme' };

export function ThemeToggle({ labels = EN }: { labels?: Labels }) {
  // null on the server and during hydration: the theme is only known in the browser.
  const theme = useSyncExternalStore<Theme | null>(subscribe, currentTheme, () => null);
  const next: Theme = theme === 'dark' ? 'light' : 'dark';
  const label = next === 'dark' ? labels.toDark : labels.toLight;

  // Default is the device setting. Switching away from it saves the choice; switching back to what
  // the device shows clears it, so the site follows the device again (e.g. at sunset on auto mode).
  function toggle() {
    const followsDevice = next === (window.matchMedia(DARK_QUERY).matches ? 'dark' : 'light');
    if (followsDevice) delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = next;
    try {
      if (followsDevice) localStorage.removeItem(THEME_STORAGE_KEY);
      else localStorage.setItem(THEME_STORAGE_KEY, next);
    } catch {
      // Storage blocked: the switch still applies to this page view.
    }
  }

  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={theme ? label : labels.toDark}
      title={theme ? label : undefined}
      disabled={!theme}
      className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-sm text-sub transition-colors hover:bg-line/60 hover:text-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:opacity-0"
    >
      {/* Shows where a click takes you: a moon in light mode, a sun in dark mode. */}
      {theme === 'dark' ? <SunIcon /> : <MoonIcon />}
    </button>
  );
}

function SunIcon() {
  return (
    <svg aria-hidden viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2.5v2M12 19.5v2M4.6 4.6l1.4 1.4M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4L6 18M18 6l1.4-1.4" />
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg aria-hidden viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round">
      <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" />
    </svg>
  );
}

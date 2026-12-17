'use client';
import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

export interface NavItem { label: string; href: string }

const isCurrent = (path: string, href: string) => path === href || path.startsWith(`${href}/`);

/** The row of links on wide screens, with the current page marked. */
export function DesktopNav({ items }: { items: NavItem[] }) {
  const path = usePathname();
  return (
    <>
      {items.map((item) => (
        <Link
          key={item.href} href={item.href} aria-current={isCurrent(path, item.href) ? 'page' : undefined}
          className="whitespace-nowrap border-b-2 border-transparent py-1 text-sm font-medium text-ink transition-colors hover:border-line aria-[current=page]:border-accent"
        >
          {item.label}
        </Link>
      ))}
    </>
  );
}

/** Phones and small tablets: one button that opens every link, instead of a row that runs off the screen. */
export function MobileMenu({ items }: { items: NavItem[] }) {
  const path = usePathname();
  // Remembering where it was opened closes it as soon as a link has taken the visitor somewhere else.
  const [openedOn, setOpenedOn] = useState<string | null>(null);
  const button = useRef<HTMLButtonElement>(null);
  const open = openedOn === path;

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      setOpenedOn(null);
      button.current?.focus();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open]);

  return (
    <>
      <button
        ref={button} type="button" aria-expanded={open} aria-controls="mobile-menu" aria-label={open ? 'Close menu' : 'Open menu'}
        onClick={() => setOpenedOn(open ? null : path)}
        className="-mr-2 inline-flex h-11 w-11 items-center justify-center rounded-sm text-ink lg:hidden"
      >
        <svg aria-hidden viewBox="0 0 24 24" className="h-6 w-6 fill-none stroke-current" strokeWidth="1.8" strokeLinecap="round">
          <path d={open ? 'M6 6l12 12M18 6L6 18' : 'M4 7h16M4 12h16M4 17h16'} />
        </svg>
      </button>
      <nav
        id="mobile-menu" aria-label="Menu" hidden={!open}
        className="absolute inset-x-0 top-full max-h-[calc(100dvh-4rem)] overflow-y-auto border-b border-line bg-surface shadow-lg lg:hidden"
      >
        <ul className="mx-auto max-w-[1200px] px-4 py-2">
          {items.map((item) => (
            <li key={item.href} className="border-b border-line last:border-0">
              <Link
                href={item.href} aria-current={isCurrent(path, item.href) ? 'page' : undefined} onClick={() => { if (path === item.href) setOpenedOn(null); }}
                className="flex min-h-12 items-center text-base font-medium text-ink aria-[current=page]:text-accent"
              >
                {item.label}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </>
  );
}

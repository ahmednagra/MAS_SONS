import Link from 'next/link';
import type { ReactNode } from 'react';
import { toQueryString } from '@/lib/query-string';

interface Row { id: number; href: string; title: string; lines: ReactNode[]; aside: ReactNode; warning?: string }

/** The list every sales page uses: tabs with counts, newest first, one link per row. */
export function SalesList<K extends string>({ base, param, tabs, current, counts, rows, nextCursor, empty }: {
  base: string;
  /** Query parameter the tabs set. */
  param: string;
  tabs: ReadonlyArray<{ key: K; label: string }>;
  current: K;
  counts: Partial<Record<K, number>>;
  rows: Row[];
  nextCursor?: number | null;
  empty: string;
}) {
  return (
    <>
      <nav aria-label="Filter" className="flex flex-wrap gap-2">
        {tabs.map((t) => (
          <Link
            key={t.key} href={`${base}${toQueryString({ [param]: t.key })}`} aria-current={t.key === current ? 'page' : undefined}
            className={`inline-flex min-h-11 items-center gap-2 rounded-sm border px-4 text-sm font-semibold ${t.key === current ? 'border-ink bg-ink text-paper' : 'border-line text-ink hover:border-ink'}`}
          >
            {t.label}<span className="tabular-nums opacity-70">{counts[t.key] ?? 0}</span>
          </Link>
        ))}
      </nav>
      {rows.length === 0 ? <p className="rounded-sm border border-dashed border-line p-6 text-sm text-sub">{empty}</p> : (
        <ul className="overflow-hidden rounded-sm border border-line bg-surface">
          {rows.map((r) => (
            <li key={r.id} className="border-b border-line last:border-0">
              <Link href={r.href} className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2 p-4 transition-colors hover:bg-paper">
                <span className="min-w-0 flex-1 basis-64">
                  <span className="block font-semibold text-ink">{r.title}</span>
                  {r.lines.filter(Boolean).map((line, i) => <span key={i} className="mt-0.5 block break-words text-sm text-sub">{line}</span>)}
                  {r.warning && <span className="mt-1 block text-sm font-medium text-accent">{r.warning}</span>}
                </span>
                <span className="text-sm text-ink sm:text-right">{r.aside}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {nextCursor != null && (
        <nav aria-label="Pages" className="flex justify-center">
          <Link href={`${base}${toQueryString({ [param]: current, cursor: nextCursor })}`} className="inline-flex min-h-11 items-center rounded-sm border border-ink px-4 text-sm font-semibold text-ink hover:bg-surface">Older →</Link>
        </nav>
      )}
    </>
  );
}

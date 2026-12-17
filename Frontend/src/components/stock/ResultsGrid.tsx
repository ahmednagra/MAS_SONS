import Link from 'next/link';
import { UnitCard } from './UnitCard';
import type { Destination } from '@/types/destinations';
import type { UnitSummary } from '@/types/stock';

// First cards are the LCP candidate on storefront pages; preload them instead of lazy-loading.
const ABOVE_FOLD_COUNT = 2;

export function ResultsGrid({
  units,
  destinations,
  nowMs,
  dense = false,
}: {
  units: UnitSummary[];
  destinations?: Destination[];
  nowMs?: number;
  /** Four columns beside a sidebar on wide screens (stock page); landing pages keep auto-fill. */
  dense?: boolean;
}) {
  if (!units.length) {
    return (
      <div className="flex flex-col items-start gap-4 rounded-sm border border-dashed border-line bg-surface p-6 sm:p-8">
        <div>
          <p className="text-lg font-semibold text-ink">No units match your search</p>
          <p className="mt-1 max-w-prose text-sm text-sub">Remove a filter to see more, or tell us what you need and we’ll look for it at auction in Japan.</p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link href="/request" className="inline-flex min-h-10 items-center rounded-sm bg-accent px-4 text-sm font-semibold text-accent-ink hover:opacity-90">Ask us to find one</Link>
          <Link href="/stock" className="inline-flex min-h-10 items-center rounded-sm border border-ink px-4 text-sm font-semibold text-ink hover:bg-paper">See all stock</Link>
        </div>
      </div>
    );
  }
  return (
    <div className={dense ? 'grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-4' : 'grid grid-cols-[repeat(auto-fill,minmax(260px,1fr))] gap-4'}>
      {units.map((unit, index) => (
        <UnitCard key={unit.id} unit={unit} priority={index < ABOVE_FOLD_COUNT} destinations={destinations} nowMs={nowMs} />
      ))}
    </div>
  );
}

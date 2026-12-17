'use client';
import Link from 'next/link';
import { useDestinationPreference } from '@/lib/destination-preference';
import type { Destination } from '@/types/destinations';

const MODE_LABEL: Record<string, string> = { roro: 'RoRo', container: 'Container', both: 'RoRo or container' };

/** Every port we ship to, with the chosen one highlighted and a quote link per row. */
export function PortTable({ destinations }: { destinations: Destination[] }) {
  const [code] = useDestinationPreference();
  if (!destinations.length) return null;
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-line text-left font-mono text-[11px] uppercase tracking-[0.14em] text-sub">
            <th scope="col" className="py-2.5 pr-4 font-semibold">Port</th>
            <th scope="col" className="hidden py-2.5 pr-4 font-semibold sm:table-cell">Country</th>
            <th scope="col" className="hidden py-2.5 pr-4 font-semibold sm:table-cell">From</th>
            <th scope="col" className="hidden py-2.5 pr-4 font-semibold sm:table-cell">Method</th>
            <th scope="col" className="py-2.5 pr-4 text-right font-semibold">Days</th>
            <th scope="col" className="py-2.5 text-right font-semibold"><span className="sr-only">Actions</span></th>
          </tr>
        </thead>
        <tbody>
          {destinations.map((d) => {
            const chosen = d.country_code === code;
            return (
              <tr key={d.country_code} className={`border-b border-line ${chosen ? 'bg-accent/5' : ''}`}>
                <td className="py-3 pr-4 font-medium text-ink">
                  <Link href={`/destinations/${d.country_code}`} className="underline-offset-4 hover:underline">{d.primary_port}</Link>
                  <span className="block text-xs font-normal text-sub sm:hidden">{d.country_name}</span>
                  {chosen && <span className="inline-block rounded-sm bg-accent sm:ml-2 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-accent-ink">your port</span>}
                </td>
                <td className="hidden py-3 pr-4 text-sub sm:table-cell">{d.country_name}</td>
                <td className="hidden py-3 pr-4 text-sub sm:table-cell">{d.origin_port}</td>
                <td className="hidden py-3 pr-4 text-sub sm:table-cell">{d.shipping_mode ? MODE_LABEL[d.shipping_mode] : '—'}</td>
                <td className="py-3 pr-4 text-right font-mono tabular-nums text-ink">{d.estimated_transit_days != null ? `≈${d.estimated_transit_days}` : '—'}</td>
                <td className="py-3 text-right">
                  <Link href={`/request?destination=${d.country_code}`} className="whitespace-nowrap text-xs font-medium text-accent inline-flex min-h-6 items-center underline-offset-4 hover:underline">C&amp;F quote →</Link>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

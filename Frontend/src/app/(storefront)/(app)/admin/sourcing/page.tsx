import { Suspense } from 'react';
import { redirect } from 'next/navigation';
import { SalesList } from '@/components/admin/SalesList';
import { getAccessToken } from '@/lib/session';
import { SOURCING_STATUSES, SOURCING_STATUS_LABEL, formatMoment, formatMoney } from '@/lib/sales';
import { getStaffSourcingListServer } from '@/services/sales';

type Search = Promise<Record<string, string | string[] | undefined>>;

export const metadata = { title: 'Sourcing requests — staff' };

async function Sourcing({ searchParams }: { searchParams: Search }) {
  const params = await searchParams;
  const token = await getAccessToken();
  if (!token) redirect('/login');
  const cursor = Number(params.cursor) || undefined;
  const status = SOURCING_STATUSES.find((s) => s === params.status) ?? 'pending';
  const { items, counts, next_cursor } = await getStaffSourcingListServer({ status, cursor }, token);
  return (
    <SalesList
      base="/admin/sourcing" param="status" current={status} counts={counts} nextCursor={next_cursor}
      tabs={SOURCING_STATUSES.map((key) => ({ key, label: SOURCING_STATUS_LABEL[key] }))}
      empty={status === 'pending' ? 'No new requests.' : 'None yet.'}
      rows={items.map((r) => ({
        id: r.id, href: `/admin/sourcing/${r.id}`, title: r.contact_name,
        lines: [[r.make, r.model_description].filter(Boolean).join(' · ').slice(0, 200), r.destination_name && `To ${r.destination_name}`],
        aside: <>{r.budget_max_usd != null && <span className="block font-semibold tabular-nums">Up to {formatMoney(r.budget_max_usd)}</span>}<span className="text-sub">{formatMoment(r.created_at)}</span></>,
      }))}
    />
  );
}

export default function SourcingPage({ searchParams }: { searchParams: Search }) {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Sourcing requests</h1>
        <p className="mt-2 max-w-prose text-sm text-sub">Buyers who asked us to find something. When you have it, start a quote from their request.</p>
      </div>
      <Suspense fallback={<div className="h-64 animate-pulse rounded-sm bg-surface" />}>
        <Sourcing searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

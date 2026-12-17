import { Suspense } from 'react';
import { redirect } from 'next/navigation';
import { SalesList } from '@/components/admin/SalesList';
import { getAccessToken } from '@/lib/session';
import { INCOTERM_LABEL, QUOTE_STATUSES, QUOTE_STATUS_LABEL, formatMoment, formatMoney, unitName } from '@/lib/sales';
import { getStaffQuotesServer } from '@/services/sales';

type Search = Promise<Record<string, string | string[] | undefined>>;

export const metadata = { title: 'Quotes — staff' };

async function Quotes({ searchParams }: { searchParams: Search }) {
  const params = await searchParams;
  const token = await getAccessToken();
  if (!token) redirect('/login');
  const cursor = Number(params.cursor) || undefined;
  const status = QUOTE_STATUSES.find((s) => s === params.status) ?? 'pending';
  const { items, counts, next_cursor } = await getStaffQuotesServer({ status, cursor }, token);
  return (
    <SalesList
      base="/admin/quotes" param="status" current={status} counts={counts} nextCursor={next_cursor}
      tabs={QUOTE_STATUSES.map((key) => ({ key, label: QUOTE_STATUS_LABEL[key] }))}
      empty={status === 'pending' ? 'Nothing to answer. New requests appear here.' : 'None yet.'}
      rows={items.map((q) => ({
        id: q.id, href: `/admin/quotes/${q.id}`, title: unitName(q),
        lines: [`${q.contact_name} · ${INCOTERM_LABEL[q.incoterm]} to ${q.destination_name}`, q.status === 'closed' && (q.order_id ? `Became order ${q.order_id}` : q.close_reason)],
        warning: q.unit_taken && q.status !== 'closed' ? 'Another buyer has paid for this unit' : undefined,
        aside: <>{q.quoted_price_usd != null && <span className="block font-semibold tabular-nums">{formatMoney(q.quoted_price_usd)}</span>}<span className="text-sub">{formatMoment(q.created_at)}</span></>,
      }))}
    />
  );
}

export default function QuotesPage({ searchParams }: { searchParams: Search }) {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Quotes</h1>
        <p className="mt-2 max-w-prose text-sm text-sub">Buyers who want a price for one of our units. The site promises an answer within one business day.</p>
      </div>
      <Suspense fallback={<div className="h-64 animate-pulse rounded-sm bg-surface" />}>
        <Quotes searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

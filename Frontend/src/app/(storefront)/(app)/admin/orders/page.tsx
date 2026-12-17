import { Suspense } from 'react';
import { redirect } from 'next/navigation';
import { SalesList } from '@/components/admin/SalesList';
import { getAccessToken } from '@/lib/session';
import { INCOTERM_LABEL, ORDER_VIEWS, ORDER_VIEW_LABEL, PAYMENT_LABEL, SHIPPING_LABEL, formatMoney, unitName } from '@/lib/sales';
import { getStaffOrdersServer } from '@/services/sales';

type Search = Promise<Record<string, string | string[] | undefined>>;

export const metadata = { title: 'Orders — staff' };

async function Orders({ searchParams }: { searchParams: Search }) {
  const params = await searchParams;
  const token = await getAccessToken();
  if (!token) redirect('/login');
  const cursor = Number(params.cursor) || undefined;
  const view = ORDER_VIEWS.find((v) => v === params.view) ?? 'open';
  const { items, counts, next_cursor } = await getStaffOrdersServer({ view, cursor }, token);
  return (
    <SalesList
      base="/admin/orders" param="view" current={view} counts={counts} nextCursor={next_cursor}
      tabs={ORDER_VIEWS.map((key) => ({ key, label: ORDER_VIEW_LABEL[key] }))}
      empty={view === 'open' ? 'No open orders. Create one from a quote when the buyer says yes.' : 'None yet.'}
      rows={items.map((o) => ({
        id: o.id, href: `/admin/orders/${o.id}`, title: `Order ${o.id} · ${unitName(o)}`,
        lines: [`${o.contact_name} · ${INCOTERM_LABEL[o.incoterm]} to ${o.destination_name}`, o.cancel_reason],
        warning: o.unit_taken && !o.cancelled_at ? 'Another buyer has paid for this unit' : undefined,
        aside: <><span className="block font-semibold tabular-nums">{formatMoney(o.final_price_usd)}</span>{!o.cancelled_at && <><span className="block">{PAYMENT_LABEL[o.payment_status]}</span><span className="text-sub">{SHIPPING_LABEL[o.shipping_status]}</span></>}</>,
      }))}
    />
  );
}

export default function OrdersPage({ searchParams }: { searchParams: Search }) {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Orders</h1>
        <p className="mt-2 max-w-prose text-sm text-sub">Quotes the buyer accepted. Payment first, then shipping.</p>
      </div>
      <Suspense fallback={<div className="h-64 animate-pulse rounded-sm bg-surface" />}>
        <Orders searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

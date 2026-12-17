import type { Metadata } from 'next';
import Link from 'next/link';
import { Suspense } from 'react';
import { redirect } from 'next/navigation';
import { getCurrentUser } from '@/lib/get-current-user';
import { getAccessToken } from '@/lib/session';
import { INCOTERM_LABEL, PAYMENT_LABEL, SHIPPING_LABEL, formatMoney } from '@/lib/sales';
import { getOrdersServer } from '@/services/orders';

export const metadata: Metadata = { title: 'Your orders — M.A.S & SONS' };

// Reads the session cookie, so it stays out of the page's top level and behind
// Suspense (docs/authentication-with-cache-components.md), matching account/page.tsx.
async function OrdersContent() {
  const user = await getCurrentUser();
  if (!user) redirect('/login?next=/account/orders');

  const token = await getAccessToken();
  const orders = await getOrdersServer(token!, { limit: 24 });
  if (!orders.length) {
    return <p className="mt-4 text-sm text-sub">No orders yet. An order appears here once you accept a quote.</p>;
  }

  return (
    <ul className="mt-6 flex flex-col gap-3">
      {orders.map((order) => (
          <li key={order.id}>
            <Link
              href={`/account/orders/${order.id}`}
              className="flex items-center justify-between gap-4 rounded-sm border border-line bg-surface p-4 hover:border-ink"
            >
              <div className="min-w-0">
                <p className="font-medium text-ink">{order.unit_make ? `${order.unit_year} ${order.unit_make} ${order.unit_model}` : `Order #${order.id}`}</p>
                <p className="mt-0.5 font-mono text-[11px] text-sub">
                  {formatMoney(order.final_price_usd)} · {INCOTERM_LABEL[order.incoterm]} · {order.destination_name}
                </p>
              </div>
              <div className="shrink-0 text-right">
                <p className="text-xs font-medium text-ink">{order.cancelled_at ? 'Cancelled' : PAYMENT_LABEL[order.payment_status]}</p>
                <p className="mt-0.5 font-mono text-[10.5px] text-sub">{!order.cancelled_at && SHIPPING_LABEL[order.shipping_status]}</p>
              </div>
            </Link>
          </li>
      ))}
    </ul>
  );
}

function OrdersSkeleton() {
  return <div className="mt-6 h-40 animate-pulse rounded-sm bg-surface" />;
}

export default function OrdersPage() {
  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight text-ink">Orders</h1>
      <Suspense fallback={<OrdersSkeleton />}>
        <OrdersContent />
      </Suspense>
    </div>
  );
}

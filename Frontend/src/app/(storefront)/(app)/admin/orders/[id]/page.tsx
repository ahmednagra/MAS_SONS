import { Suspense } from 'react';
import Link from 'next/link';
import { notFound, redirect } from 'next/navigation';
import { BuyerCard } from '@/components/admin/BuyerCard';
import { CancelOrderForm, PaymentPanel, ShippingPanel } from '@/components/admin/OrderPanels';
import { OrderFulfillmentForm } from '@/components/account/OrderFulfillmentForm';
import { Card } from '@/components/ui';
import { getAccessToken } from '@/lib/session';
import { INCOTERM_LABEL, formatMoment, formatMoney, unitName } from '@/lib/sales';
import { UNIT_STATUS_LABEL } from '@/lib/unit-status';
import { getStaffOrderServer } from '@/services/sales';

export const metadata = { title: 'Order — staff' };

async function OrderDetail({ params }: { params: Promise<{ id: string }> }) {
  const id = Number((await params).id);
  if (!Number.isInteger(id) || id <= 0) notFound();
  const token = await getAccessToken();
  if (!token) redirect('/login');
  const order = await getStaffOrderServer(id, token);
  if (!order) notFound();

  return (
    <>
      <div>
        <p className="text-sm"><Link href="/admin/orders" className="text-sub underline-offset-4 hover:text-ink hover:underline">← Orders</Link></p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-ink">Order {order.id}: {unitName(order)}</h1>
        <p className="mt-1 text-sm text-sub">{formatMoney(order.final_price_usd)} {INCOTERM_LABEL[order.incoterm]} to {order.destination_name}</p>
      </div>
      {order.cancelled_at && <p className="rounded-sm border border-line bg-surface p-4 text-sm text-ink"><strong>Cancelled</strong> {formatMoment(order.cancelled_at)}. {order.cancel_reason}</p>}
      {!order.cancelled_at && order.unit_taken && <p role="alert" className="rounded-sm border border-accent/40 bg-surface p-4 text-sm text-ink">Another buyer has paid for this unit. Don’t take payment for this order: tell {order.contact_name}, then cancel it.</p>}
      <BuyerCard
        name={order.contact_name} email={order.contact_email} whatsapp={order.contact_whatsapp} subject={`Your order #${order.id}: ${unitName(order)}`}
        facts={[
          ['Ordered', formatMoment(order.created_at)],
          ['Unit', <Link key="u" href={`/admin/stock/${order.unit_slug}`} className="font-medium underline underline-offset-2">{UNIT_STATUS_LABEL[order.unit_status]}</Link>],
          ...(order.quote_request_id ? [['Quote', <Link key="q" href={`/admin/quotes/${order.quote_request_id}`} className="font-medium underline underline-offset-2">Request {order.quote_request_id}</Link>] as [string, React.ReactNode]] : []),
        ]}
      />
      <div className="grid gap-6 lg:grid-cols-2">
        <PaymentPanel order={order} />
        <ShippingPanel order={order} />
      </div>
      {!order.cancelled_at && (
        <Card>
          <h2 className="text-lg font-semibold text-ink">Who it ships to</h2>
          <p className="mt-1 max-w-prose text-sm text-sub">Goes on the bill of lading. Buyers with an account can fill this in themselves.</p>
          <OrderFulfillmentForm orderId={order.id} details={order.fulfillment_details} />
        </Card>
      )}
      <CancelOrderForm order={order} />
    </>
  );
}

export default function OrderDetailPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <div className="flex flex-col gap-6">
      <Suspense fallback={<div className="h-64 animate-pulse rounded-sm bg-surface" />}>
        <OrderDetail params={params} />
      </Suspense>
    </div>
  );
}

import { Suspense } from 'react';
import Link from 'next/link';
import { notFound, redirect } from 'next/navigation';
import { BuyerCard } from '@/components/admin/BuyerCard';
import { CloseQuoteForm, CreateOrderForm, SendQuoteForm } from '@/components/admin/QuoteForms';
import { QuoteBreakdown } from '@/components/sales/QuoteBreakdown';
import { Card } from '@/components/ui';
import { getAccessToken } from '@/lib/session';
import { INCOTERM_LABEL, QUOTE_STATUS_LABEL, formatDay, formatMoment, formatMoney, unitName } from '@/lib/sales';
import { UNIT_STATUS_LABEL } from '@/lib/unit-status';
import { getStaffQuoteServer } from '@/services/sales';

export const metadata = { title: 'Quote — staff' };

async function QuoteDetail({ params }: { params: Promise<{ id: string }> }) {
  const id = Number((await params).id);
  if (!Number.isInteger(id) || id <= 0) notFound();
  const token = await getAccessToken();
  if (!token) redirect('/login');
  const quote = await getStaffQuoteServer(id, token);
  if (!quote) notFound();
  const name = unitName(quote);
  const open = quote.status !== 'closed';
  const unitLink = <Link href={`/admin/stock/${quote.unit_slug}`} className="font-medium underline underline-offset-2">{UNIT_STATUS_LABEL[quote.unit_status]}</Link>;

  return (
    <>
      <div>
        <p className="text-sm"><Link href="/admin/quotes" className="text-sub underline-offset-4 hover:text-ink hover:underline">← Quotes</Link></p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-ink">{name}</h1>
        <p className="mt-1 text-sm text-sub">Request {quote.id} · {quote.order_id ? 'Ordered' : QUOTE_STATUS_LABEL[quote.status]}</p>
      </div>
      {quote.order_id && <p className="text-sm text-ink">This became <Link href={`/admin/orders/${quote.order_id}`} className="font-semibold underline underline-offset-2">order {quote.order_id}</Link>.</p>}
      {open && quote.unit_taken && <p role="alert" className="rounded-sm border border-accent/40 bg-surface p-4 text-sm text-ink">Another buyer has paid for this unit, so you can’t sell it to {quote.contact_name}. Offer something similar, or close the request.</p>}
      <BuyerCard
        name={quote.contact_name} email={quote.contact_email} whatsapp={quote.contact_whatsapp} message={quote.notes} subject={`Your quote for the ${name} (#${quote.id})`}
        facts={[
          ['Wants', `${INCOTERM_LABEL[quote.incoterm]} to ${quote.destination_name}`],
          ['Asked', formatMoment(quote.created_at)],
          ['Our list price', quote.unit_price_usd == null ? 'Not set' : `${formatMoney(quote.unit_price_usd)} FOB ${quote.unit_port ?? ''}`],
          ['Unit', unitLink],
          ...(quote.sourcing_request_id ? [['From', <Link key="s" href={`/admin/sourcing/${quote.sourcing_request_id}`} className="font-medium underline underline-offset-2">Sourcing request {quote.sourcing_request_id}</Link>] as [string, React.ReactNode]] : []),
        ]}
      />
      {quote.quoted_at && (
        <Card>
          <h2 className="text-lg font-semibold text-ink">The quote we sent</h2>
          <p className="mb-3 mt-1 text-sm text-sub">
            {formatMoment(quote.quoted_at)}{quote.quoted_by_name ? ` by ${quote.quoted_by_name}` : ''}{quote.quote_valid_until ? ` · valid until ${formatDay(quote.quote_valid_until)}` : ''}
          </p>
          <QuoteBreakdown quote={quote} />
          {quote.quote_message && <p className="mt-3 max-w-prose whitespace-pre-line break-words text-sm text-ink">{quote.quote_message}</p>}
        </Card>
      )}
      {open && !quote.unit_taken && quote.status === 'quoted' && <CreateOrderForm key={`order-${quote.quoted_at}`} quote={quote} />}
      {open && !quote.unit_taken && (
        <Card>
          <h2 className="mb-1 text-lg font-semibold text-ink">{quote.quoted_at ? 'Change the quote' : 'Send a quote'}</h2>
          <SendQuoteForm quote={quote} />
        </Card>
      )}
      {!quote.order_id && <CloseQuoteForm quote={quote} />}
    </>
  );
}

export default function QuoteDetailPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <div className="flex flex-col gap-6">
      <Suspense fallback={<div className="h-64 animate-pulse rounded-sm bg-surface" />}>
        <QuoteDetail params={params} />
      </Suspense>
    </div>
  );
}

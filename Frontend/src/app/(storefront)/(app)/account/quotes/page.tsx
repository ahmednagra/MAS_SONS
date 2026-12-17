import type { Metadata } from 'next';
import Link from 'next/link';
import { Suspense } from 'react';
import { redirect } from 'next/navigation';
import { QuoteBreakdown } from '@/components/sales/QuoteBreakdown';
import { getAccessToken } from '@/lib/session';
import { INCOTERM_LABEL, formatDay, unitName } from '@/lib/sales';
import { getQuoteRequestsServer } from '@/services/quote-requests/quote-requests.server';

export const metadata: Metadata = { title: 'Your quotes — M.A.S & SONS' };

async function Quotes() {
  const token = await getAccessToken();
  if (!token) redirect('/login?next=/account/quotes');
  const quotes = await getQuoteRequestsServer(token);
  if (!quotes.length) {
    return <p className="mt-4 text-sm text-sub">No quotes yet. Open a unit in <Link href="/stock" className="font-medium text-ink underline underline-offset-2">stock</Link> and ask for a price.</p>;
  }
  return (
    <ul className="mt-6 flex flex-col gap-4">
      {quotes.map((q) => (
        <li key={q.id} className="rounded-sm border border-line bg-surface p-5">
          <h2 className="font-semibold text-ink">{unitName(q)}</h2>
          <p className="mb-3 mt-0.5 text-sm text-sub">{INCOTERM_LABEL[q.incoterm]} to {q.destination_name} · asked {formatDay(q.created_at)} · reference #{q.id}</p>
          {q.quoted_price_usd == null ? (
            <p className="text-sm text-ink">{q.status === 'closed' ? 'This request is closed.' : 'We’re working out your price. You’ll get it by email within one business day.'}</p>
          ) : (
            <>
              <QuoteBreakdown quote={q} />
              {q.quote_message && <p className="mt-3 max-w-prose whitespace-pre-line break-words text-sm text-ink">{q.quote_message}</p>}
              {q.status === 'quoted' && q.quote_valid_until && <p className="mt-3 text-sm text-sub">Valid until {formatDay(q.quote_valid_until)}. To go ahead, contact us with reference #{q.id}. Don’t pay anything before you have our pro-forma invoice.</p>}
              {q.status === 'closed' && <p className="mt-3 text-sm text-sub">This request is closed. If you bought it, see <Link href="/account/orders" className="font-medium text-ink underline underline-offset-2">your orders</Link>.</p>}
            </>
          )}
        </li>
      ))}
    </ul>
  );
}

export default function QuotesPage() {
  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight text-ink">Quotes</h1>
      <Suspense fallback={<div className="mt-6 h-40 animate-pulse rounded-sm bg-surface" />}>
        <Quotes />
      </Suspense>
    </div>
  );
}

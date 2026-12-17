import { Suspense } from 'react';
import Link from 'next/link';
import { notFound, redirect } from 'next/navigation';
import { BuyerCard } from '@/components/admin/BuyerCard';
import { OfferUnitForm, SourcingStatusButtons } from '@/components/admin/SourcingForms';
import { Card } from '@/components/ui';
import { getAccessToken } from '@/lib/session';
import { INCOTERM_LABEL, QUOTE_STATUS_LABEL, SOURCING_STATUS_LABEL, TIMEFRAME_LABEL, formatMoment, formatMoney } from '@/lib/sales';
import { listDestinationsServer } from '@/services/destinations';
import { getStaffSourcingServer } from '@/services/sales';

export const metadata = { title: 'Sourcing request — staff' };

async function SourcingDetail({ params }: { params: Promise<{ id: string }> }) {
  const id = Number((await params).id);
  if (!Number.isInteger(id) || id <= 0) notFound();
  const token = await getAccessToken();
  if (!token) redirect('/login');
  const request = await getStaffSourcingServer(id, token);
  if (!request) notFound();
  const destinations = request.destination_country ? [] : await listDestinationsServer();

  return (
    <>
      <div>
        <p className="text-sm"><Link href="/admin/sourcing" className="text-sub underline-offset-4 hover:text-ink hover:underline">← Sourcing requests</Link></p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-ink">Request {request.id}</h1>
        <p className="mt-1 text-sm text-sub">{SOURCING_STATUS_LABEL[request.status]}</p>
      </div>
      <BuyerCard
        name={request.contact_name} email={request.contact_email} whatsapp={request.contact_whatsapp} message={request.model_description} subject={`Your request #${request.id}`}
        facts={[
          ['Make', request.make ?? 'Any'],
          ['Budget', request.budget_max_usd == null ? 'Not given' : `Up to ${formatMoney(request.budget_max_usd)}`],
          ['Grade', request.min_auction_grade ? `${request.min_auction_grade} and up` : 'Any'],
          ['Wants', `${request.quote_type ? INCOTERM_LABEL[request.quote_type] : 'Price term not given'}${request.destination_name ? ` to ${request.destination_name}` : ', no destination given'}`],
          ['Buying', request.buying_timeframe ? TIMEFRAME_LABEL[request.buying_timeframe] ?? request.buying_timeframe : 'Not sure yet'],
          ['Asked', formatMoment(request.created_at)],
        ]}
      />
      {request.offers.length > 0 && (
        <Card>
          <h2 className="text-lg font-semibold text-ink">Units we offered</h2>
          <ul className="mt-3 flex flex-col gap-2 text-sm">
            {request.offers.map((o) => (
              <li key={o.quote_request_id}><Link href={`/admin/quotes/${o.quote_request_id}`} className="font-medium text-ink underline underline-offset-2">{o.unit_name}</Link> <span className="text-sub">· {QUOTE_STATUS_LABEL[o.status]}</span></li>
            ))}
          </ul>
        </Card>
      )}
      {request.status !== 'closed' && (
        <Card>
          <h2 className="text-lg font-semibold text-ink">Offer one of our units</h2>
          <p className="mt-1 max-w-prose text-sm text-sub">It doesn’t have to be on the website yet. If you bought it for this buyer, add it to stock first. Nothing is sent until you send the quote.</p>
          <OfferUnitForm request={request} destinations={destinations} />
        </Card>
      )}
      <SourcingStatusButtons request={request} />
    </>
  );
}

export default function SourcingDetailPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <div className="flex flex-col gap-6">
      <Suspense fallback={<div className="h-64 animate-pulse rounded-sm bg-surface" />}>
        <SourcingDetail params={params} />
      </Suspense>
    </div>
  );
}

import { Fragment, Suspense } from 'react';
import Link from 'next/link';
import { notFound, redirect } from 'next/navigation';
import { getAccessToken } from '@/lib/session';
import { getAdminUnitBySlugServer } from '@/services/stock/stock.server';
import { getCurrentUser } from '@/lib/get-current-user';
import { isBuyingStaff } from '@/lib/buying';
import { isPublicStatus } from '@/lib/unit-status';
import { getTradeServer } from '@/services/buying';
import { getTermsServer } from '@/services/reference';
import { BuyingPanel } from '@/components/admin/BuyingPanel';
import { EnquiryCard } from '@/components/admin/EnquiryCard';
import { CostsPanel } from '@/components/admin/CostsPanel';
import { FeaturesPanel } from '@/components/admin/FeaturesPanel';
import { PhotosPanel } from '@/components/admin/PhotosPanel';
import { PublishChecklist } from '@/components/admin/PublishChecklist';
import { SheetPanel } from '@/components/admin/SheetPanel';
import { UnitDetailsForm } from '@/components/admin/UnitDetailsForm';
import { UnitStatusPanel } from '@/components/admin/UnitStatusPanel';

// `params` is itself a request-time API under Cache Components, same as cookies() — it and the
// fetch it drives stay out of the page's top level and behind Suspense
// (docs/authentication-with-cache-components.md's "push dynamic access down").
async function UnitContent({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const token = await getAccessToken();
  if (!token) redirect('/login');
  const unit = await getAdminUnitBySlugServer(slug, token);
  if (!unit) notFound();
  const trade = isBuyingStaff(await getCurrentUser()) ? await getTradeServer(unit.id, token) : null;
  const terms = await getTermsServer();
  // Whichever is being worked on comes first: the purchase until we own the unit, then the listing.
  const undecided = ['offered', 'valued', 'declined'].includes(unit.status);
  const buying = trade && (
    <Fragment key="buying">
      <BuyingPanel trade={trade} />
      <CostsPanel trade={trade} />
    </Fragment>
  );

  return (
    <>
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">{[unit.year, unit.make, unit.model].filter(Boolean).join(' ')}</h1>
        {isPublicStatus(unit.status) && <Link href={`/stock/${unit.slug}`} className="text-sm font-semibold text-accent underline underline-offset-2">See it on the website</Link>}
      </div>
      <UnitStatusPanel unit={unit} />
      <PublishChecklist unit={unit} />
      {trade?.enquiry && <EnquiryCard enquiry={trade.enquiry} />}
      {undecided && buying}
      <PhotosPanel unit={unit} />
      <SheetPanel unit={unit} />
      <UnitDetailsForm unit={unit} terms={terms} />
      <FeaturesPanel unit={unit} />
      {!undecided && buying}
    </>
  );
}

// Reads the staff endpoint: the public GET /stock/{slug} answers 404 for anything buyers can't see.
export default function AdminUnitPage({ params }: { params: Promise<{ slug: string }> }) {
  return (
    <div className="flex flex-col gap-6">
      <Suspense fallback={<div className="h-64 animate-pulse rounded-sm bg-surface" />}>
        <UnitContent params={params} />
      </Suspense>
    </div>
  );
}

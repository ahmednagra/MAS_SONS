import { Suspense } from 'react';
import { cacheLife, cacheTag } from 'next/cache';
import { notFound } from 'next/navigation';
import { getDestinationInfoServer } from '@/services/destinations';
import { searchStockServer } from '@/services/stock/stock.server';
import { ShippingGuide } from '@/components/destinations/ShippingGuide';
import { ResultsGrid } from '@/components/stock/ResultsGrid';

async function getCachedDestination(country: string) {
  'use cache';
  cacheLife('days');
  cacheTag(`destination:${country}`);
  return getDestinationInfoServer(country);
}

// Cached apart from the destination, under the `stock` tag, so a unit taken off sale leaves this page at once.
// No per-unit shipping restriction exists in the schema yet — every unit ships everywhere, so
// this is a general stock sample, not one filtered by destination.
async function getCachedFeatured() {
  'use cache';
  cacheLife('hours');
  cacheTag('stock');
  return (await searchStockServer({ limit: 24 })).items;
}

async function DestinationBody({ params }: { params: Promise<{ country: string }> }) {
  const { country } = await params;
  const [info, featured] = await Promise.all([getCachedDestination(country.toUpperCase()), getCachedFeatured()]);
  if (!info) notFound();
  return (
    <>
      <ShippingGuide info={info} />
      <ResultsGrid units={featured} />
    </>
  );
}

// Route params are runtime data under Cache Components, so they are awaited behind Suspense (as in stock/[slug]).
export default function DestinationPage({ params }: { params: Promise<{ country: string }> }) {
  return (
    <div className="mx-auto max-w-[1200px] px-4 py-10">
      <Suspense fallback={<div role="status" aria-label="Loading destination" className="h-96 animate-pulse rounded-sm bg-surface" />}>
        <DestinationBody params={params} />
      </Suspense>
    </div>
  );
}

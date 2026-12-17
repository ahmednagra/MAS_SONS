import { Suspense } from 'react';
import { cacheLife, cacheTag } from 'next/cache';
import { PageHeader } from '@/components/layout/PageHeader';
import { listDestinationsServer } from '@/services/destinations';
import { getUnitBySlugServer } from '@/services/stock/stock.server';
import { RequestForm, type RequestPrefill } from './RequestForm';

export const metadata = {
  title: 'Request a Quote or Sourcing — M.A.S & SONS',
  description: 'Ask for an FOB, C&F or CIF quote on a unit in stock, or tell us what to find at Japanese auction. No account needed.',
};

type RawParams = Record<string, string | string[] | undefined>;

async function getDestinations() {
  'use cache';
  cacheLife('days');
  cacheTag('destinations');
  return listDestinationsServer();
}

const str = (v: string | string[] | undefined, max = 120) => (typeof v === 'string' ? v.slice(0, max) : undefined);

export default function RequestPage({ searchParams }: { searchParams: Promise<RawParams> }) {
  return (
    <main className="mx-auto max-w-[880px] px-4 py-16">
      <PageHeader
        eyebrow="Quote & sourcing"
        title="Tell us what you need. We reply with a written price."
        description="One form for both cases: a quote on a unit already in stock, or a brief for us to bid on at Japanese auction. Either way you get a written price before you commit."
      />
      <Suspense fallback={<div className="h-[32rem] rounded-sm border border-line bg-surface" aria-busy />}>
        <RequestFormLoader searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function RequestFormLoader({ searchParams }: { searchParams: Promise<RawParams> }) {
  const [params, destinations] = await Promise.all([searchParams, getDestinations()]);
  const slug = str(params.unit, 200);
  // A link from an old page or email may name a unit that has been sold since; then it is a request to find one.
  const unit = slug ? await getUnitBySlugServer(slug).catch(() => null) : null;
  const prefill: RequestPrefill = {
    make: str(params.make, 60),
    model: str(params.model),
    destination: str(params.destination, 2)?.toUpperCase(),
    unit: unit?.slug,
    unitId: unit?.id,
    unitTitle: unit ? `${unit.year} ${unit.make} ${unit.model}` : undefined,
  };
  return <RequestForm destinations={destinations} prefill={prefill} />;
}

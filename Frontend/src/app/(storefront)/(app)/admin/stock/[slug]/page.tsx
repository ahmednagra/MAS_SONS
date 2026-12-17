import { Suspense } from 'react';
import { notFound, redirect } from 'next/navigation';
import { getAccessToken } from '@/lib/session';
import { getAdminUnitBySlugServer } from '@/services/stock/stock.server';
import { SpecGrid } from '@/components/stock/SpecGrid';
import { InspectionSheet } from '@/components/stock/InspectionSheet';
import { UnitStatusPanel } from '@/components/admin/UnitStatusPanel';
import { PriceForm } from '../PriceForm';

// `params` is itself a request-time API under Cache Components, same as cookies() — it and the
// fetch it drives stay out of the page's top level and behind Suspense
// (docs/authentication-with-cache-components.md's "push dynamic access down").
async function UnitContent({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const token = await getAccessToken();
  if (!token) redirect('/login');
  const unit = await getAdminUnitBySlugServer(slug, token);
  if (!unit) notFound();

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight text-ink">{unit.year} {unit.make} {unit.model}</h1>
      <UnitStatusPanel unit={unit} />
      <SpecGrid unit={unit} />
      <InspectionSheet unit={unit} />
      <PriceForm unitId={unit.id} initialPrice={unit.price_usd} />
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

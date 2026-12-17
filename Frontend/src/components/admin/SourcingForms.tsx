'use client';
import { useState, useTransition } from 'react';
import { offerUnit, setSourcingStatus } from '@/app/(storefront)/(app)/admin/sales-actions';
import { Button } from '@/components/ui';
import { INCOTERM_LABEL } from '@/lib/sales';
import type { Destination } from '@/types/destinations';
import type { StaffSourcingRequest } from '@/types/sourcing-requests';
import { FieldGrid, SaveBar, SelectField, TextField } from './fields';
import { useAdminForm } from './useAdminForm';

export function OfferUnitForm({ request, destinations }: { request: StaffSourcingRequest; destinations: Destination[] }) {
  const { onSubmit, pending, outcome } = useAdminForm((values) => offerUnit(request.id, values), { done: 'Opening the quote…' });
  return (
    <form onSubmit={onSubmit} className="mt-4 flex flex-col gap-4">
      <FieldGrid>
        <TextField label="Unit reference or page address" name="unit_ref" required placeholder="toyota-hiace-3fa9c1d2" />
        {!request.destination_country && <SelectField label="Destination" name="destination_country" required options={Object.fromEntries(destinations.map((d) => [d.country_code, `${d.primary_port}, ${d.country_name}`]))} empty="Choose" />}
        {!request.quote_type && <SelectField label="Price term" name="incoterm" required options={INCOTERM_LABEL} empty="Choose" />}
      </FieldGrid>
      <SaveBar label="Start a quote" pending={pending} outcome={outcome} />
    </form>
  );
}

export function SourcingStatusButtons({ request }: { request: StaffSourcingRequest }) {
  const [error, setError] = useState<string>();
  const [pending, startTransition] = useTransition();
  const change = (status: StaffSourcingRequest['status']) => startTransition(async () => {
    const result = await setSourcingStatus(request.id, status).catch(() => ({ error: 'The connection was lost. Check it and try again.' }));
    startTransition(() => setError(result.error));
  });
  return (
    <div className="flex flex-wrap items-center gap-3">
      {request.status === 'pending' && <Button type="button" disabled={pending} onClick={() => change('sourcing')}>We’re looking for it</Button>}
      {request.status === 'closed'
        ? <Button type="button" variant="secondary" disabled={pending} onClick={() => change(request.offers.length ? 'found' : 'sourcing')}>Reopen</Button>
        : <Button type="button" variant="secondary" disabled={pending} onClick={() => change('closed')}>Close request</Button>}
      {error && <p role="alert" className="text-sm text-accent">{error}</p>}
    </div>
  );
}

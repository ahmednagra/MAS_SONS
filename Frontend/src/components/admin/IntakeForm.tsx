'use client';
import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { addUnit } from '@/app/(storefront)/(app)/admin/buying-actions';
import { CHANNEL_LABEL } from '@/lib/buying';
import { termsOf } from '@/lib/names';
import type { Term } from '@/types/reference';
import { FieldGrid, NameInput, SaveBar, SelectField, TextField } from './fields';
import { useAdminForm } from './useAdminForm';

export function IntakeForm({ terms }: { terms: Term[] }) {
  const router = useRouter();
  const [owned, setOwned] = useState(false);
  const { onSubmit, pending, outcome } = useAdminForm(
    async (changes) => {
      const result = await addUnit({ ...changes, already_owned: String(owned) });
      if (result.slug) router.push(`/admin/stock/${result.slug}`);
      return result;
    },
    { done: 'Unit added. Opening it…' },
  );

  return (
    <form onSubmit={onSubmit} className="flex max-w-4xl flex-col gap-8">
      <fieldset className="flex flex-col gap-2 text-sm text-ink">
        <legend className="mb-2 text-lg font-semibold">Where is it now?</legend>
        <label className="flex items-center gap-2">
          <input type="radio" checked={!owned} onChange={() => setOwned(false)} className="accent-accent" /> A seller is offering it to us
        </label>
        <label className="flex items-center gap-2">
          <input type="radio" checked={owned} onChange={() => setOwned(true)} className="accent-accent" /> We already own it
        </label>
        {owned && <p className="text-sub">It starts as a draft. Its purchase must already be in your existing dealer ledger, because no entry is made here.</p>}
      </fieldset>

      <section aria-labelledby="unit-heading" className="flex flex-col gap-4">
        <h2 id="unit-heading" className="text-lg font-semibold text-ink">Unit</h2>
        <FieldGrid>
          <SelectField label="Type" name="category" options={{ vehicle: 'Vehicle', equipment: 'Heavy equipment' }} empty={null} />
          <NameInput label="Make" name="make" terms={termsOf(terms, 'make')} required />
          <NameInput label="Model" name="model" terms={termsOf(terms, 'model')} required />
          <TextField label="Year (if known)" name="year" inputMode="numeric" />
          <TextField label="Chassis or serial no. (if known)" name="chassis_number" />
        </FieldGrid>
      </section>

      {!owned && (
        <section aria-labelledby="seller-heading" className="flex flex-col gap-4">
          <h2 id="seller-heading" className="text-lg font-semibold text-ink">Seller</h2>
          <FieldGrid>
            <TextField label="Name or company" name="seller_name" required />
            <TextField label="Phone" name="seller_phone" type="tel" />
            <SelectField label="How they contacted us" name="channel" options={CHANNEL_LABEL} />
            <TextField label="Asking price (¥, if any)" name="asking_price_jpy" inputMode="numeric" />
          </FieldGrid>
        </section>
      )}
      <SaveBar label="Add unit" pending={pending} outcome={outcome} />
    </form>
  );
}

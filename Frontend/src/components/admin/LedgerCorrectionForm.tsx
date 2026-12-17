'use client';
import { correctLedgerEntry } from '@/app/(storefront)/(app)/admin/buying-actions';
import { IDENTITY_LABEL, todayInJapan } from '@/lib/buying';
import type { LedgerEntry } from '@/types/buying';
import { FieldGrid, SaveBar, SelectField, TextField } from './fields';
import { useAdminForm } from './useAdminForm';

export function LedgerCorrectionForm({ entry }: { entry: LedgerEntry }) {
  const { onSubmit, pending, outcome } = useAdminForm((changes) => correctLedgerEntry(entry.id, changes), { initial: entry, done: 'Corrected entry added' });
  const field = (name: keyof LedgerEntry) => ({ name, defaultValue: String(entry[name] ?? '') });

  return (
    <form onSubmit={onSubmit} className="mt-3 flex flex-col gap-4 border-t border-line pt-4">
      <p className="text-sm text-sub">This adds a new entry with the right details. Entry {entry.id} stays in the ledger, marked as corrected.</p>
      <FieldGrid>
        <TextField label="Date" type="date" max={todayInJapan()} {...field('transaction_date')} required />
        <TextField label="Features" {...field('features')} required />
        <TextField label="Price (¥)" inputMode="numeric" {...field('price_jpy')} required={entry.entry_type === 'purchase'} />
        {entry.entry_type === 'purchase' && (
          <>
            <TextField label="Name" {...field('party_name')} required />
            <TextField label="Address" {...field('party_address')} required />
            <TextField label="Occupation" {...field('party_occupation')} required />
            <TextField label="Age" inputMode="numeric" {...field('party_age')} />
            <SelectField label="Identity checked by" name="identity_method" defaultValue={entry.identity_method ?? ''} options={IDENTITY_LABEL} empty={null} />
          </>
        )}
        <TextField label="Reason for the correction" name="reason" required maxLength={500} />
      </FieldGrid>
      <SaveBar label="Add corrected entry" pending={pending} outcome={outcome} />
    </form>
  );
}

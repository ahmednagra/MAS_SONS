'use client';
import Link from 'next/link';
import { useState } from 'react';
import { saveTrade } from '@/app/(storefront)/(app)/admin/buying-actions';
import { Card } from '@/components/ui';
import { CHANNEL_LABEL, IDENTITY_LABEL, todayInJapan } from '@/lib/buying';
import type { Trade } from '@/types/buying';
import { FieldGrid, SaveBar, SelectField, TextField } from './fields';
import { useAdminForm } from './useAdminForm';

/** The saved values under the same names the form uses. */
function initialValues(trade: Trade): Record<string, unknown> {
  const seller = Object.fromEntries(Object.entries(trade.seller ?? {}).map(([k, v]) => [`seller.${k}`, v]));
  return { 'seller.kind': 'individual', ...trade, ...seller };
}

export function BuyingPanel({ trade }: { trade: Trade }) {
  const initial = initialValues(trade);
  const { onSubmit, pending, outcome } = useAdminForm((changes) => saveTrade(trade.unit_id, changes), { initial, done: 'Buying details saved' });
  const [kind, setKind] = useState(trade.seller?.kind ?? 'individual');
  const locked = trade.purchase_locked;
  const field = (name: string) => ({ name, defaultValue: String(initial[name] ?? '') });

  return (
    <Card>
      <h2 className="text-lg font-semibold text-ink">Buying</h2>
      <p className="mt-1 text-sm text-sub">
        {locked ? (
          <>Already bought, so the seller and purchase details are fixed. To correct a mistake, use the <Link href="/admin/ledger" className="font-medium text-ink underline underline-offset-2">dealer ledger</Link>.</>
        ) : (
          'Only buying staff see this. Fields marked * are needed for the dealer ledger before you can mark the unit as purchased. Amounts include tax.'
        )}
      </p>
      <form onSubmit={onSubmit} className="mt-4 flex flex-col gap-6">
        <fieldset disabled={locked} className="flex flex-col gap-4">
          <legend className="mb-3 text-sm font-semibold text-ink">Seller</legend>
          <FieldGrid>
            <SelectField
              label="Seller type" name="seller.kind" value={kind} onChange={(e) => setKind(e.target.value as typeof kind)}
              options={{ individual: 'Private person', company: 'Company' }} empty={null}
            />
            <TextField label={kind === 'company' ? 'Company name *' : 'Name *'} {...field('seller.name')} />
            {kind === 'company'
              ? <TextField key="contact" label="Contact person *" {...field('seller.contact_name')} />
              : <TextField key="born" label="Date of birth *" type="date" max={todayInJapan()} {...field('seller.date_of_birth')} />}
            <TextField label="Address *" {...field('seller.address')} />
            <TextField label={kind === 'company' ? 'Line of business *' : 'Occupation *'} {...field('seller.occupation')} />
            <SelectField label="Identity checked by *" name="identity_method" defaultValue={trade.identity_method ?? ''} options={IDENTITY_LABEL} />
            <TextField label="Phone" type="tel" {...field('seller.phone')} />
            <TextField label="Email" type="email" {...field('seller.email')} />
            <TextField label="LINE ID" {...field('seller.line_id')} />
            <TextField label="Invoice no. (T + 13 digits)" {...field('seller.invoice_number')} />
          </FieldGrid>
          <p className="text-xs text-sub">Never write down a My Number (個人番号). Only note that you saw the card.</p>
        </fieldset>
        <fieldset disabled={locked} className="flex flex-col gap-4">
          <legend className="mb-3 text-sm font-semibold text-ink">Offer and purchase</legend>
          <FieldGrid>
            <TextField label="Our offer (¥)" inputMode="numeric" {...field('offer_price_jpy')} />
            <TextField label="Purchase price (¥) *" inputMode="numeric" {...field('purchase_price_jpy')} />
            <TextField label="Purchase date *" type="date" max={todayInJapan()} {...field('purchased_on')} />
          </FieldGrid>
        </fieldset>
        <fieldset className="flex flex-col gap-4">
          <legend className="mb-3 text-sm font-semibold text-ink">Other</legend>
          <FieldGrid>
            <SelectField label="How they contacted us" name="channel" defaultValue={trade.channel ?? ''} options={CHANNEL_LABEL} />
            <TextField label="Asking price (¥)" inputMode="numeric" {...field('asking_price_jpy')} />
            <TextField label="Collected on" type="date" {...field('collected_on')} />
            <TextField label="Sale price received (¥)" inputMode="numeric" {...field('sale_price_jpy')} />
          </FieldGrid>
        </fieldset>
        <SaveBar label="Save buying details" pending={pending} outcome={outcome} />
      </form>
    </Card>
  );
}

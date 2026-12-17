'use client';
import { useState, useTransition, type FormEvent } from 'react';
import { closeQuote, createOrder, reopenQuote, sendQuote } from '@/app/(storefront)/(app)/admin/sales-actions';
import { Button, Card, FormField } from '@/components/ui';
import { INCOTERM_LABEL, QUOTE_ITEM_LABEL, formatMoney } from '@/lib/sales';
import type { QuoteItems, StaffQuote } from '@/types/quote-requests';
import { FieldGrid, SaveBar, SelectField, TextField } from './fields';

const OFFLINE = { error: 'The connection was lost. Check it and try again.' };
const AREA = 'rounded-sm border border-line bg-surface px-3 py-2 text-sm text-ink';

/** "１,４５０", "$1,450" and "1450" are the same amount. null: not a number. */
function amount(raw: string): number | null {
  const text = raw.normalize('NFKC').replace(/[$,\s]/g, '');
  if (!text) return 0;
  return /^\d+(\.\d{1,2})?$/.test(text) ? Number(text) : null;
}

export function SendQuoteForm({ quote }: { quote: StaffQuote }) {
  // Only the lines this price term can contain, so nobody adds insurance to a C&F price.
  const lines: Array<keyof QuoteItems> = ['unit', ...(quote.incoterm === 'FOB' ? [] : ['freight'] as const), ...(quote.incoterm === 'CIF' ? ['insurance'] as const : []), 'inspection', 'documents', 'other'];
  const [values, setValues] = useState<Partial<Record<keyof QuoteItems, string>>>(() => Object.fromEntries(
    lines.map((k) => [k, String(quote.quote_items?.[k] || (k === 'unit' ? quote.unit_price_usd ?? '' : ''))]),
  ));
  const [outcome, setOutcome] = useState<{ error?: string; message?: string }>({});
  const [pending, startTransition] = useTransition();
  const amounts = lines.map((k) => amount(values[k] ?? ''));
  const total = amounts.some((n) => n === null) ? null : amounts.reduce<number>((sum, n) => sum + (n ?? 0), 0);

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const bad = lines.find((_, i) => amounts[i] === null);
    if (bad) return setOutcome({ error: `${QUOTE_ITEM_LABEL[bad]} isn’t a number. Write it like 1450 or 1,450.50.` });
    startTransition(async () => {
      const result = await sendQuote(quote.id, {
        items: Object.fromEntries(lines.map((k, i) => [k, amounts[i] ?? 0])),
        message: String(form.get('message') ?? '').trim() || null,
        valid_days: Number(form.get('valid_days')),
        previous_quoted_at: quote.quoted_at ?? null,
      }).catch(() => OFFLINE);
      startTransition(() => setOutcome(result.error ? { error: result.error } : { message: `Quote sent to ${quote.contact_email}` }));
    });
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4">
      <p className="max-w-prose text-sm text-sub">The buyer asked for {INCOTERM_LABEL[quote.incoterm]}. Leave a line empty if it doesn’t apply. Amounts are in US dollars.</p>
      <FieldGrid>
        {lines.map((k) => (
          <TextField
            key={k} label={`${QUOTE_ITEM_LABEL[k]}${k === 'unit' || k === 'freight' || k === 'insurance' ? ' *' : ''}`} name={k} inputMode="decimal" value={values[k] ?? ''}
            onChange={(e) => { setOutcome({}); setValues((v) => ({ ...v, [k]: e.target.value })); }}
          />
        ))}
      </FieldGrid>
      <p aria-live="polite" className="border-y border-line py-3 text-sm text-ink">
        Total <strong className="ml-2 text-xl tabular-nums">{total == null ? '—' : formatMoney(total)}</strong> {INCOTERM_LABEL[quote.incoterm]}
      </p>
      <FormField label="Message to the buyer (optional)">
        <textarea name="message" defaultValue={quote.quote_message ?? ''} rows={3} maxLength={2000} placeholder="For example the next sailing date, or an answer to their question" className={AREA} />
      </FormField>
      <div className="max-w-xs"><SelectField label="Valid for" name="valid_days" defaultValue="7" options={{ 7: '7 days', 14: '14 days', 30: '30 days' }} empty={null} /></div>
      <SaveBar label={quote.quoted_at ? 'Send a new quote' : 'Send quote'} pending={pending} outcome={outcome} />
    </form>
  );
}

export function CreateOrderForm({ quote }: { quote: StaffQuote }) {
  const [price, setPrice] = useState(String(quote.quoted_price_usd ?? ''));
  const [error, setError] = useState<string>();
  const [pending, startTransition] = useTransition();
  return (
    <Card>
      <h2 className="text-lg font-semibold text-ink">The buyer said yes</h2>
      <p className="mt-1 max-w-prose text-sm text-sub">Create the order at the price you agreed. The unit stays on sale until you mark the deposit as received.</p>
      <form
        className="mt-4 flex flex-wrap items-end gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          const value = amount(price);
          if (!value) return setError('Enter the agreed price, like 11450 or 11,450.50.');
          setError(undefined);
          startTransition(async () => { const result = await createOrder(quote.id, value); startTransition(() => setError(result?.error)); });
        }}
      >
        <TextField label={`Agreed price, ${INCOTERM_LABEL[quote.incoterm]} (US$)`} name="price" inputMode="decimal" value={price} onChange={(e) => setPrice(e.target.value)} />
        <Button disabled={pending}>{pending ? 'Creating…' : 'Create order'}</Button>
      </form>
      {error && <p role="alert" className="mt-3 text-sm text-accent">{error}</p>}
    </Card>
  );
}

export function CloseQuoteForm({ quote }: { quote: StaffQuote }) {
  const [error, setError] = useState<string>();
  const [pending, startTransition] = useTransition();
  const run = (action: () => Promise<{ error?: string }>) => startTransition(async () => {
    const result = await action().catch(() => OFFLINE);
    startTransition(() => setError(result.error));
  });
  if (quote.status === 'closed') {
    return (
      <Card>
        <h2 className="text-lg font-semibold text-ink">Closed without a sale</h2>
        {quote.close_reason && <p className="mt-1 max-w-prose break-words text-sm text-sub">{quote.close_reason}</p>}
        <Button type="button" variant="secondary" disabled={pending} className="mt-4" onClick={() => run(() => reopenQuote(quote.id))}>{pending ? 'Reopening…' : 'Reopen'}</Button>
        {error && <p role="alert" className="mt-3 text-sm text-accent">{error}</p>}
      </Card>
    );
  }
  return (
    <details className="text-sm">
      <summary className="w-fit text-sub underline underline-offset-2 hover:text-ink">Close without a sale</summary>
      <form className="mt-3 flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); const reason = String(new FormData(e.currentTarget).get('reason') ?? ''); run(() => closeQuote(quote.id, reason)); }}>
        <TextField label="Why? Only staff see this" name="reason" required maxLength={500} />
        <Button variant="secondary" disabled={pending}>{pending ? 'Closing…' : 'Close request'}</Button>
      </form>
      {error && <p role="alert" className="mt-3 text-sm text-accent">{error}</p>}
    </details>
  );
}

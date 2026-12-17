'use client';
import Link from 'next/link';
import { useState, useTransition } from 'react';
import { cancelOrder, setPayment, setShipping } from '@/app/(storefront)/(app)/admin/sales-actions';
import { Button, Card } from '@/components/ui';
import { PAYMENT_LABEL, PAYMENT_STEPS, SHIPPING_LABEL, SHIPPING_STEPS, formatMoment } from '@/lib/sales';
import type { PaymentStatus, ShippingStatus, StaffOrder } from '@/types/orders';
import { SelectField, TextField } from './fields';

const OFFLINE = { error: 'The connection was lost. Check it and try again.' };

const PAYMENT_ACTION: Record<PaymentStatus, { button: string; effect: string }> = {
  pending_invoice: { button: '', effect: '' },
  invoiced: { button: 'Mark invoice as sent', effect: 'Send the pro-forma invoice yourself first. The buyer isn’t emailed about this step.' },
  deposit_paid: { button: 'Mark deposit as received', effect: 'Check the money is in the bank account. This reserves the unit and emails the buyer.' },
  paid: { button: 'Mark as paid in full', effect: 'Check the money is in the bank account. The buyer is emailed.' },
};

function Steps<K extends string>({ steps, labels, current }: { steps: readonly K[]; labels: Record<K, string>; current: K }) {
  const at = steps.indexOf(current);
  return (
    <ol className="mt-4 flex flex-col gap-2 text-sm">
      {steps.map((s, i) => (
        <li key={s} aria-current={i === at ? 'step' : undefined} className={`flex items-center gap-2.5 ${i > at ? 'text-sub' : 'text-ink'} ${i === at ? 'font-semibold' : ''}`}>
          <span aria-hidden className={`h-2.5 w-2.5 flex-none rounded-full border ${i <= at ? 'border-accent bg-accent' : 'border-sub'}`} />{labels[s]}
        </li>
      ))}
    </ol>
  );
}

/** The usual next step as one button, and a correction form behind a link for when something was marked by mistake. */
function StepPanel<K extends string>({ id, title, steps, labels, current, next, locked, askInvoice, onSave, children }: {
  id: string;
  title: string;
  steps: readonly K[];
  labels: Record<K, string>;
  current: K;
  next: { to: K; button: string; effect: string } | null;
  locked: boolean;
  askInvoice?: boolean;
  onSave: (to: K, invoice?: string) => Promise<{ error?: string }>;
  children?: React.ReactNode;
}) {
  const [outcome, setOutcome] = useState<{ error?: string; message?: string }>({});
  const [invoice, setInvoice] = useState('');
  const [pending, startTransition] = useTransition();
  const save = (to: K) => startTransition(async () => {
    const result = await onSave(to, invoice.trim() || undefined).catch(() => OFFLINE);
    startTransition(() => setOutcome(result.error ? { error: result.error } : { message: `Changed to: ${labels[to].toLowerCase()}` }));
  });
  return (
    <Card>
      <h2 id={id} className="text-lg font-semibold text-ink">{title}</h2>
      <Steps steps={steps} labels={labels} current={current} />
      {children}
      {!locked && next && (
        <form className="mt-5 flex flex-col items-start gap-3 border-t border-line pt-4" onSubmit={(e) => { e.preventDefault(); save(next.to); }}>
          {askInvoice && <TextField label="Invoice number" name="invoice" required maxLength={50} value={invoice} onChange={(e) => setInvoice(e.target.value)} />}
          <p className="max-w-prose text-sm text-sub">{next.effect}</p>
          <Button disabled={pending}>{pending ? 'Saving…' : next.button}</Button>
        </form>
      )}
      {outcome.error && <p role="alert" className="mt-3 max-w-prose text-sm text-accent">{outcome.error}</p>}
      <p role="status" className="mt-3 text-sm text-ink empty:hidden">{outcome.message}</p>
      {!locked && (
        <details className="mt-3 text-sm">
          <summary className="w-fit text-sub underline underline-offset-2 hover:text-ink">Choose another step</summary>
          <form
            className="mt-3 flex flex-wrap items-end gap-3"
            onSubmit={(e) => { e.preventDefault(); const to = String(new FormData(e.currentTarget).get('step')) as K; if (to !== current) save(to); else setOutcome({ message: 'That’s already the current step' }); }}
          >
            <SelectField key={current} label="Step" name="step" defaultValue={current} options={Object.fromEntries(steps.map((s) => [s, labels[s]]))} empty={null} />
            <Button variant="secondary" disabled={pending}>Change</Button>
          </form>
        </details>
      )}
    </Card>
  );
}

export function PaymentPanel({ order }: { order: StaffOrder }) {
  const to = PAYMENT_STEPS[PAYMENT_STEPS.indexOf(order.payment_status) + 1] as PaymentStatus | undefined;
  return (
    <StepPanel
      id="payment" title="Payment" steps={PAYMENT_STEPS} labels={PAYMENT_LABEL} current={order.payment_status} locked={!!order.cancelled_at}
      next={to ? { to, ...PAYMENT_ACTION[to] } : null} askInvoice={!order.invoice_number}
      onSave={(payment_status, invoice_number) => setPayment(order.id, { payment_status, expected_status: order.payment_status, invoice_number })}
    >
      {order.invoice_number && <p className="mt-4 text-sm text-ink">Invoice <span className="font-mono">{order.invoice_number}</span></p>}
      {order.payment_status === 'paid' && !order.cancelled_at && order.unit_status !== 'sold' && (
        <p className="mt-4 max-w-prose text-sm text-ink">
          Paid in full. <Link href={`/admin/stock/${order.unit_slug}`} className="font-semibold underline underline-offset-2">Enter the sale price and mark the unit as sold</Link>, which writes the dealer ledger.
        </p>
      )}
    </StepPanel>
  );
}

export function ShippingPanel({ order }: { order: StaffOrder }) {
  const to = SHIPPING_STEPS[SHIPPING_STEPS.indexOf(order.shipping_status) + 1] as ShippingStatus | undefined;
  const waiting = order.payment_status === 'pending_invoice' || order.payment_status === 'invoiced';
  return (
    <StepPanel
      id="shipping" title="Shipping" steps={SHIPPING_STEPS} labels={SHIPPING_LABEL} current={order.shipping_status} locked={!!order.cancelled_at || waiting}
      next={to ? { to, button: `Mark as ${SHIPPING_LABEL[to].toLowerCase()}`, effect: 'The buyer is emailed about each step.' } : null}
      onSave={(shipping_status) => setShipping(order.id, { shipping_status, expected_status: order.shipping_status })}
    >
      {order.shipping_status_updated_at && <p className="mt-4 text-sm text-sub">Last changed {formatMoment(order.shipping_status_updated_at)}</p>}
      {waiting && !order.cancelled_at && <p className="mt-4 text-sm text-sub">Shipping starts once the deposit is received.</p>}
      {order.payment_status === 'deposit_paid' && <p className="mt-4 max-w-prose text-sm font-medium text-accent">The balance isn’t paid. Don’t release the bill of lading yet.</p>}
    </StepPanel>
  );
}

export function CancelOrderForm({ order }: { order: StaffOrder }) {
  const [error, setError] = useState<string>();
  const [pending, startTransition] = useTransition();
  const paid = order.payment_status === 'deposit_paid' || order.payment_status === 'paid';
  if (order.cancelled_at || !['pending', 'booked'].includes(order.shipping_status) || order.unit_status === 'sold') return null;
  return (
    <details className="text-sm">
      <summary className="w-fit text-sub underline underline-offset-2 hover:text-ink">Cancel this order</summary>
      <p className="mt-3 max-w-prose text-ink">
        This can’t be undone. {paid ? 'The unit goes back on sale. Return the buyer’s money yourself, and note it below. ' : ''}The buyer isn’t emailed, so tell them yourself. The quote stays open, so you can make a new order from it.
      </p>
      <form
        className="mt-3 flex flex-wrap items-end gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          const reason = String(new FormData(e.currentTarget).get('reason') ?? '');
          startTransition(async () => { const result = await cancelOrder(order.id, reason).catch(() => OFFLINE); startTransition(() => setError(result.error)); });
        }}
      >
        <TextField label="Why? Only staff see this" name="reason" required maxLength={500} />
        <Button variant="secondary" disabled={pending}>{pending ? 'Cancelling…' : 'Cancel order'}</Button>
      </form>
      {error && <p role="alert" className="mt-3 text-accent">{error}</p>}
    </details>
  );
}

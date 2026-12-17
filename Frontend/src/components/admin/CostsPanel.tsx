'use client';
import { useState, useTransition } from 'react';
import { addCost, removeCost } from '@/app/(storefront)/(app)/admin/buying-actions';
import { Card } from '@/components/ui';
import { COST_LABEL, formatYen, todayInJapan } from '@/lib/buying';
import type { Trade } from '@/types/buying';
import { FieldGrid, SaveBar, SelectField, TextField } from './fields';
import { useAdminForm } from './useAdminForm';

export function CostsPanel({ trade }: { trade: Trade }) {
  const { onSubmit, pending, outcome } = useAdminForm((changes) => addCost(trade.unit_id, changes), { done: 'Cost added', resetAfter: true });
  const [removing, startRemoving] = useTransition();
  const [removeError, setRemoveError] = useState<string>();

  const totals = [
    ['Purchase price', trade.purchase_price_jpy],
    ['Costs', trade.costs_total_jpy],
    ['Total cost', trade.total_cost_jpy],
    ['Sale price', trade.sale_price_jpy],
    [trade.profit_jpy != null && trade.profit_jpy < 0 ? 'Loss' : 'Profit', trade.profit_jpy],
  ] as const;

  return (
    <Card>
      <h2 className="text-lg font-semibold text-ink">Costs and profit</h2>
      <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-5">
        {totals.map(([label, amount]) => (
          <div key={label}>
            <dt className="text-xs font-semibold uppercase tracking-wider text-sub">{label}</dt>
            <dd className="mt-1 font-semibold tabular-nums text-ink">{formatYen(amount)}</dd>
          </div>
        ))}
      </dl>

      {trade.costs.length === 0 ? (
        <p className="mt-5 border-t border-line pt-4 text-sm text-sub">No costs added yet.</p>
      ) : (
        <ul className="mt-5 border-t border-line text-sm">
          {trade.costs.map((c) => (
            <li key={c.id} className="flex flex-wrap items-baseline gap-x-4 gap-y-1 border-b border-line py-2.5">
              <span className="w-24 tabular-nums text-sub">{c.incurred_on}</span>
              <span className="min-w-0 flex-1 break-words text-ink">{COST_LABEL[c.category]}{c.note && <span className="text-sub"> · {c.note}</span>}</span>
              <span className="tabular-nums text-ink">{formatYen(c.amount_jpy)}</span>
              <button
                type="button" disabled={removing} aria-label={`Remove ${COST_LABEL[c.category]}, ${formatYen(c.amount_jpy)}`}
                className="text-sub underline underline-offset-2 hover:text-ink disabled:opacity-50"
                onClick={() => startRemoving(async () => setRemoveError((await removeCost(trade.unit_id, c.id)).error))}
              >
                Remove
              </button>
            </li>
          ))}
        </ul>
      )}
      {removeError && <p role="alert" className="mt-2 text-sm text-accent">{removeError}</p>}

      <form onSubmit={onSubmit} className="mt-5 flex flex-col gap-4">
        <FieldGrid>
          <SelectField label="Cost type" name="category" options={COST_LABEL} empty={null} />
          <TextField label="Amount (¥)" name="amount_jpy" inputMode="numeric" required />
          <TextField label="Date" name="incurred_on" type="date" max={todayInJapan()} defaultValue={todayInJapan()} required />
          <TextField label="Note (optional)" name="note" maxLength={500} />
        </FieldGrid>
        <SaveBar label="Add cost" pending={pending} outcome={outcome} />
      </form>
    </Card>
  );
}

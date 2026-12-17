'use client';
import { startTransition, useActionState, useState } from 'react';
import { Button, Card, FormField, Select } from '@/components/ui';
import { UNIT_STATUS_LABEL, UNIT_STATUS_MEANING, isFinalStatus, isPublicStatus } from '@/lib/unit-status';
import type { AdminUnit, UnitStatus } from '@/types/stock';
import { changeUnitStatus } from '@/app/(storefront)/(app)/admin/stock/actions';

const DATE = new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Tokyo' });

type Outcome = { error?: string; message?: string } | null;

export function UnitStatusPanel({ unit }: { unit: AdminUnit }) {
  const [choice, setChoice] = useState<UnitStatus | ''>('');
  const [note, setNote] = useState('');
  // After a move (here or by a colleague) an old choice may no longer be allowed.
  const target = choice && unit.next_statuses.includes(choice) ? choice : '';

  const [state, submit, pending] = useActionState(async (): Promise<Outcome> => {
    if (!target) return { error: 'Choose a new status first' };
    const result = await changeUnitStatus(unit.id, { status: target, expected_status: unit.status, note });
    if (result.error) return { error: result.error }; // choice and note stay as typed
    setChoice('');
    setNote('');
    return { message: `Status changed to ${UNIT_STATUS_LABEL[target].toLowerCase()}` };
  }, null);

  return (
    <section aria-labelledby="status-heading" className="grid gap-6 lg:grid-cols-2">
      <Card>
        <h2 id="status-heading" className="text-lg font-semibold text-ink">Status</h2>
        <p className="mt-2 text-sm text-ink">
          <span className="font-semibold">{UNIT_STATUS_LABEL[unit.status]}</span>
          {' · '}
          {isPublicStatus(unit.status) ? 'Visible to buyers' : 'Hidden from buyers'}
        </p>
        <p className="mt-1 text-sm text-sub">{UNIT_STATUS_MEANING[unit.status]}</p>

        {unit.next_statuses.length === 0 ? (
          <p className="mt-4 border-t border-line pt-4 text-sm text-sub">This is a final status, so it can’t be changed.</p>
        ) : (
          <form
            // onSubmit, not action: React resets a form after its action, which would blank the visible
            // choice after an error while the button still named the old one.
            onSubmit={(e) => {
              e.preventDefault();
              startTransition(submit);
            }}
            className="mt-4 flex flex-col gap-4 border-t border-line pt-4"
          >
            <FormField label="Move to">
              <Select value={target} onChange={(e) => setChoice(e.target.value as UnitStatus | '')} aria-describedby="status-effect">
                <option value="">Choose a status</option>
                {unit.next_statuses.map((s) => <option key={s} value={s}>{UNIT_STATUS_LABEL[s]}</option>)}
              </Select>
            </FormField>
            <div id="status-effect" aria-live="polite" className="text-sm text-sub empty:hidden">
              {target && (
                <>
                  <p>{UNIT_STATUS_MEANING[target]}</p>
                  {isFinalStatus(target) && <p className="mt-1 font-semibold text-ink">This is final. You can’t move the unit again afterwards.</p>}
                </>
              )}
            </div>
            <FormField label="Note (optional)">
              <textarea
                value={note}
                onChange={(e) => setNote(e.target.value)}
                maxLength={1000}
                rows={2}
                className="rounded-sm border border-line bg-surface px-3 py-2 text-sm text-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
              />
            </FormField>
            <Button disabled={pending} className="self-start">
              {pending ? 'Saving…' : target ? `Move to ${UNIT_STATUS_LABEL[target].toLowerCase()}` : 'Change status'}
            </Button>
          </form>
        )}
        {state?.error && <p role="alert" className="mt-3 text-sm text-accent">{state.error}</p>}
        <p role="status" className="mt-3 text-sm text-ink empty:hidden">{state?.message}</p>
      </Card>

      <Card>
        <h2 className="text-lg font-semibold text-ink">History</h2>
        {unit.status_history.length === 0 ? (
          <p className="mt-2 text-sm text-sub">No changes recorded yet.</p>
        ) : (
          <ol className="mt-3 flex flex-col gap-3">
            {unit.status_history.map((h) => (
              <li key={h.id} className="border-l-2 border-line pl-3 text-sm">
                <p className="text-ink">{UNIT_STATUS_LABEL[h.from_status]} → <span className="font-semibold">{UNIT_STATUS_LABEL[h.to_status]}</span></p>
                <p className="text-xs text-sub">{DATE.format(new Date(h.created_at))} JST · {h.changed_by_name ?? 'Former staff member'}</p>
                {h.note && <p className="mt-1 whitespace-pre-line break-words text-sub">{h.note}</p>}
              </li>
            ))}
          </ol>
        )}
      </Card>
    </section>
  );
}

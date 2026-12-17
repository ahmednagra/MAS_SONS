'use client';
import { useState, useTransition } from 'react';
import { addName, removeName, saveName } from '@/app/(storefront)/(app)/admin/names-actions';
import { Button } from '@/components/ui';
import type { FormChanges } from '@/types/buying';
import type { StaffTerm, TermInput, TermKind } from '@/types/reference';
import type { UnitCategory } from '@/types/stock';
import { FieldGrid, SaveBar, SelectField, TextField } from './fields';
import { useAdminForm } from './useAdminForm';

const USED_FOR = { vehicle: 'Vehicles', equipment: 'Heavy equipment' };

/** Form values as the API wants them. Other names may be separated by a Japanese or an English comma. */
function toInput(values: FormChanges): TermInput {
  return {
    label_ja: values.label_ja ?? null,
    category: (values.category as UnitCategory | null) ?? null,
    other_names: (values.other_names ?? '').split(/[,、，]/).map((n) => n.trim()).filter(Boolean),
  };
}

function SharedFields({ kind, initial }: { kind: TermKind; initial?: FormChanges }) {
  return (
    <>
      <TextField label="Japanese name" name="label_ja" defaultValue={initial?.label_ja ?? ''} maxLength={100} lang="ja" />
      <TextField label="Other names, with commas" name="other_names" defaultValue={initial?.other_names ?? ''} maxLength={3000} lang="ja" />
      {['make', 'model', 'body_type'].includes(kind) && (
        <SelectField label="Used for" name="category" defaultValue={initial?.category ?? ''} options={USED_FOR} empty="Both" />
      )}
    </>
  );
}

export function AddNameForm({ kind }: { kind: TermKind }) {
  const { onSubmit, pending, outcome } = useAdminForm(
    (values) => addName({ ...toInput(values), kind, label_en: values.label_en ?? '' }),
    { done: 'Name added. Units that were waiting for it now use it.', resetAfter: true },
  );
  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4">
      <FieldGrid>
        <TextField label="English name" name="label_en" required maxLength={100} />
        <SharedFields kind={kind} />
      </FieldGrid>
      <p className="max-w-prose text-sm text-sub">Check the spelling: the English name can’t be changed once units use it.</p>
      <SaveBar label="Add name" pending={pending} outcome={outcome} />
    </form>
  );
}

export function EditNameForm({ term }: { term: StaffTerm }) {
  const initial = { label_ja: term.label_ja ?? null, other_names: term.other_names.join('、') || null, category: term.category ?? null };
  const { onSubmit, pending, outcome } = useAdminForm((changes) => saveName(term.id, toInput({ ...initial, ...changes })), { initial, done: 'Saved' });
  const [removing, startRemoving] = useTransition();
  const [removeError, setRemoveError] = useState<string>();

  return (
    <form onSubmit={onSubmit} className="mt-3 flex flex-col gap-4 pb-2">
      <FieldGrid><SharedFields kind={term.kind} initial={initial} /></FieldGrid>
      <SaveBar label="Save" pending={pending} outcome={outcome} />
      {term.units === 0 && (
        <Button
          type="button" variant="ghost" disabled={removing} className="self-start px-0! underline underline-offset-2" aria-label={`Delete ${term.label_en}`}
          onClick={() => startRemoving(async () => setRemoveError((await removeName(term.id)).error))}
        >
          Delete this name
        </Button>
      )}
      {removeError && <p role="alert" className="text-sm text-accent">{removeError}</p>}
    </form>
  );
}

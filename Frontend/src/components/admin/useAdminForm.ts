'use client';
import { startTransition, useActionState, type FormEvent } from 'react';
import type { FormChanges } from '@/types/buying';

interface Outcome {
  error?: string;
  message?: string;
}

// Japanese keyboards often leave digits full-width (１２３); amounts are often typed with commas or a yen sign.
const NUMBER = /(_jpy|_usd|_km|_cc|_hours|_age|^year|^party_age)$/;
const CODE = /(phone|_number|email|line_id)$/;

function clean(name: string, raw: string): string {
  const value = raw.trim();
  if (NUMBER.test(name)) return value.normalize('NFKC').replace(/[,\s¥\\円$]/g, '');
  return CODE.test(name) ? value.normalize('NFKC') : value;
}

/**
 * Saves only the fields that differ from `initial`, so two people editing different fields don't undo each other.
 * Uses onSubmit rather than a form action because React blanks a form after its action, which would lose the
 * typed values when saving fails.
 */
export function useAdminForm(
  save: (changes: FormChanges) => Promise<{ error?: string }>,
  { initial = {}, done, resetAfter = false }: { initial?: object; done: string; resetAfter?: boolean },
) {
  const [outcome, submit, pending] = useActionState(async (_prev: Outcome, form: HTMLFormElement): Promise<Outcome> => {
    const before = initial as Record<string, unknown>;
    const changes: FormChanges = {};
    for (const [name, raw] of new FormData(form)) {
      const value = clean(name, String(raw));
      if (value !== String(before[name] ?? '')) changes[name] = value || null;
    }
    if (!Object.keys(changes).length) return { message: 'No changes to save' };
    const result = await save(changes);
    if (result.error) return { error: result.error };
    if (resetAfter) form.reset();
    return { message: done };
  }, {});

  const onSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    startTransition(() => submit(form));
  };
  return { onSubmit, pending, outcome };
}

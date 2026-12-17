'use server';
import { updateTag } from 'next/cache';
import { z } from 'zod';
import { runAdminAction, type SaveResult } from '@/lib/admin-action';
import { TERM_KINDS } from '@/lib/names';
import { addTermServer, removeTermServer, updateTermServer } from '@/services/reference';
import type { TermInput, TermKind } from '@/types/reference';

const Id = z.number().int().positive();
const Name = z.string().trim().min(1).max(100);
const Input = z.object({
  label_ja: Name.nullable(),
  category: z.enum(['vehicle', 'equipment']).nullable(),
  other_names: z.array(Name).max(30),
});
const New = Input.extend({ kind: z.enum(TERM_KINDS), label_en: Name });

const INVALID = { error: 'Names can be up to 100 characters, with at most 30 other names.' };

async function change(run: (token: string) => Promise<unknown>): Promise<SaveResult> {
  return runAdminAction(async (token) => {
    await run(token);
    updateTag('reference');
  });
}

export async function addName(input: TermInput & { kind: TermKind; label_en: string }): Promise<SaveResult> {
  const parsed = New.safeParse(input);
  return parsed.success ? change((token) => addTermServer(parsed.data, token)) : INVALID;
}

export async function saveName(id: number, input: TermInput): Promise<SaveResult> {
  const parsed = Input.safeParse(input);
  return parsed.success && Id.safeParse(id).success ? change((token) => updateTermServer(id, parsed.data, token)) : INVALID;
}

export async function removeName(id: number): Promise<SaveResult> {
  return Id.safeParse(id).success ? change((token) => removeTermServer(id, token)) : INVALID;
}

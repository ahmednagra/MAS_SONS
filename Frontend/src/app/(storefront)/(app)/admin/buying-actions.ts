'use server';
import { refresh, updateTag } from 'next/cache';
import { z } from 'zod';
import { ApiError } from '@/lib/api-result';
import { getAccessToken } from '@/lib/session';
import { addCostServer, addUnitServer, correctLedgerServer, removeCostServer, updateTradeServer } from '@/services/buying';
import { updateUnitDetailsServer } from '@/services/stock/stock.server';
import type { FormChanges } from '@/types/buying';

export interface SaveResult {
  error?: string;
  slug?: string;
}

const Id = z.number().int().positive();
const Changes = z.record(z.string().max(60), z.string().max(5000).nullable());

/** Sign-in, input shape and error wording shared by every form below; FastAPI does the real validation. */
async function save(input: FormChanges, run: (changes: FormChanges, token: string) => Promise<SaveResult | void>): Promise<SaveResult> {
  const parsed = Changes.safeParse(input);
  if (!parsed.success) return { error: 'Some of the text is too long. Shorten it and save again.' };
  const token = await getAccessToken();
  if (!token) return { error: 'Your session has ended. Sign in again in another tab, then save.' };
  try {
    const result = await run(parsed.data, token);
    refresh();
    return result ?? {};
  } catch (error) {
    if (!(error instanceof ApiError) || error.status === 0 || error.status >= 500) {
      return { error: 'It wasn’t saved. Check your connection and try again.' };
    }
    if (!error.message.startsWith('Validation failed')) return { error: error.message };
    const fields = [...error.message.matchAll(/body\.([\w.]+)/g)].map((m) => m[1].split('.').at(-1)!.replaceAll('_', ' ').replace(/ (jpy|usd|km)$/, ''));
    return { error: `Check what you entered for: ${[...new Set(fields)].join(', ') || 'this form'}.` };
  }
}

export async function addUnit(input: FormChanges): Promise<SaveResult> {
  return save(input, async (data, token) => ({ slug: (await addUnitServer(data, token)).slug }));
}

export async function saveUnitDetails(unitId: number, input: FormChanges): Promise<SaveResult> {
  return save(input, async (data, token) => {
    const unit = await updateUnitDetailsServer(Id.parse(unitId), data, token);
    updateTag(`unit:${unit.slug}`);
    updateTag('stock');
  });
}

/** Keys that start with "seller." belong to the seller's own record. */
export async function saveTrade(unitId: number, input: FormChanges): Promise<SaveResult> {
  return save(input, async (data, token) => {
    const seller: FormChanges = {};
    const trade: Record<string, unknown> = {};
    for (const [key, value] of Object.entries(data)) {
      if (key.startsWith('seller.')) seller[key.slice(7)] = value;
      else trade[key] = value;
    }
    if (Object.keys(seller).length) trade.seller = seller;
    await updateTradeServer(Id.parse(unitId), trade, token);
  });
}

export async function addCost(unitId: number, input: FormChanges): Promise<SaveResult> {
  return save(input, async (data, token) => void (await addCostServer(Id.parse(unitId), data, token)));
}

export async function removeCost(unitId: number, costId: number): Promise<SaveResult> {
  return save({}, async (_data, token) => void (await removeCostServer(Id.parse(unitId), Id.parse(costId), token)));
}

export async function correctLedgerEntry(entryId: number, input: FormChanges): Promise<SaveResult> {
  return save(input, async (data, token) => void (await correctLedgerServer(Id.parse(entryId), data, token)));
}

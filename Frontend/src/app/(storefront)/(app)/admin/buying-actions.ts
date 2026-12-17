'use server';
import { updateTag } from 'next/cache';
import { redirect } from 'next/navigation';
import { z } from 'zod';
import { runAdminAction, type SaveResult } from '@/lib/admin-action';
import { addCostServer, addUnitServer, correctLedgerServer, removeCostServer, updateTradeServer } from '@/services/buying';
import { updateUnitDetailsServer, updateUnitFeaturesServer } from '@/services/stock/stock.server';
import type { FormChanges } from '@/types/buying';

const Id = z.number().int().positive();
const Changes = z.record(z.string().max(60), z.string().max(5000).nullable());

async function save(input: FormChanges, run: (changes: FormChanges, token: string) => Promise<SaveResult | void>): Promise<SaveResult> {
  const parsed = Changes.safeParse(input);
  if (!parsed.success) return { error: 'Some of the text is too long. Shorten it and save again.' };
  return runAdminAction((token) => run(parsed.data, token)); // FastAPI does the real validation
}

export async function addUnit(input: FormChanges): Promise<SaveResult> {
  return save(input, async (data, token) => ({ slug: (await addUnitServer(data, token)).slug }));
}

export async function saveUnitDetails(unitId: number, slug: string, input: FormChanges): Promise<SaveResult> {
  const result = await save(input, async (data, token) => {
    const unit = await updateUnitDetailsServer(Id.parse(unitId), data, token);
    updateTag(`unit:${unit.slug}`);
    updateTag('stock');
    return { slug: unit.slug };
  });
  // Giving a unit its English name also gives it a readable address, so this page has moved.
  if (result.slug && result.slug !== slug) redirect(`/admin/stock/${result.slug}`);
  return result;
}

const FeatureChanges = z.object({ add: z.array(Id).max(200), remove: z.array(Id).max(200) });

export async function saveFeatures(unitId: number, input: { add: number[]; remove: number[] }): Promise<SaveResult> {
  const parsed = FeatureChanges.safeParse(input);
  if (!parsed.success) return { error: 'That didn’t work. Reload the page and try again.' };
  return runAdminAction(async (token) => {
    const unit = await updateUnitFeaturesServer(Id.parse(unitId), parsed.data, token);
    updateTag(`unit:${unit.slug}`);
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

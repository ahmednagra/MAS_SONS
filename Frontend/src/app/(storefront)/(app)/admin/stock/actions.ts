'use server';
import { cookies } from 'next/headers';
import { updateTag } from 'next/cache';
import { z } from 'zod';
import { ApiError } from '@/lib/api-result';
import { UNIT_STATUSES } from '@/lib/unit-status';
import { updateUnitPriceServer, updateUnitStatusServer } from '@/services/stock/stock.server';
import type { UnitStatusUpdate } from '@/types/stock';

const Schema = z.object({ price_usd: z.number().positive() });

export async function updateUnitPrice(unitId: number, formData: FormData) {
  const parsed = Schema.safeParse({ price_usd: Number(formData.get('price')) });
  if (!parsed.success) return { error: parsed.error.issues[0]?.message };

  const authToken = (await cookies()).get('access_token')?.value;
  if (!authToken) return { error: 'Unauthorized' };

  const unit = await updateUnitPriceServer(unitId, parsed.data, authToken);
  updateTag(`unit:${unit.slug}`);
  // Home rails and facets render this unit too.
  updateTag('stock');
  return { data: unit };
}

const StatusSchema = z.object({
  status: z.enum(UNIT_STATUSES),
  expected_status: z.enum(UNIT_STATUSES),
  note: z.string().max(1000).optional(),
});

export async function changeUnitStatus(unitId: number, input: UnitStatusUpdate): Promise<{ error?: string }> {
  const parsed = StatusSchema.safeParse(input);
  if (!parsed.success) return { error: 'Choose a valid status' };

  const authToken = (await cookies()).get('access_token')?.value;
  if (!authToken) return { error: 'Your session has ended. Sign in again to change the status.' };

  try {
    const unit = await updateUnitStatusServer(unitId, parsed.data, authToken);
    // The unit may have just appeared on, or left, every public page that lists stock.
    updateTag(`unit:${unit.slug}`);
    updateTag('stock');
    return {};
  } catch (error) {
    if (error instanceof ApiError && error.status === 409) return { error: error.message };
    return { error: 'The status wasn’t changed. Check your connection and try again.' };
  }
}

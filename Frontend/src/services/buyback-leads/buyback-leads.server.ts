import { env } from '@/lib/env';
import { ApiError } from '@/lib/api-result';
import { logger } from '@/lib/logger';
import { ENDPOINTS } from '@/services/api/endpoints';
import type { BuybackLeadReceipt } from '@/types/buyback-leads';

const log = logger.scope('buyback-leads');
const TIMEOUT_MS = 30_000;

/** Sends the enquiry and its photos as multipart, which serverApiClient (JSON only) can't do. Never logs what the seller typed. */
export async function submitBuybackLeadServer(details: object, photos: File[]): Promise<BuybackLeadReceipt> {
  const body = new FormData();
  body.set('details', JSON.stringify(details));
  for (const photo of photos) body.append('photos', photo);

  let res: Response;
  try {
    res = await fetch(`${env.API_BASE_URL}/api/v0${ENDPOINTS.BUYBACK_LEADS.CREATE}`, { method: 'POST', body, signal: AbortSignal.timeout(TIMEOUT_MS) });
  } catch (error) {
    log.error('POST /buyback-leads unreachable', { error });
    throw new ApiError('Unreachable', { status: 0, code: 'NETWORK' });
  }
  const json = await res.json().catch(() => null);
  if (res.ok) return json as BuybackLeadReceipt;

  const fields = Array.isArray(json?.detail) ? json.detail.map((e: { loc?: unknown[] }) => String(e.loc?.at(-1))) : [];
  log.warn(`POST /buyback-leads -> ${res.status}`, { fields, requestId: json?.request_id });
  throw new ApiError(fields.join(','), { status: res.status, requestId: json?.request_id });
}

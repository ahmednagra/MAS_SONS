import 'server-only';
import { refresh } from 'next/cache';
import { ApiError } from '@/lib/api-result';
import { getAccessToken } from '@/lib/session';

export interface SaveResult {
  error?: string;
  slug?: string;
}

/** Sign-in and error wording shared by every staff Server Action. */
export async function runAdminAction(run: (token: string) => Promise<SaveResult | void>): Promise<SaveResult> {
  const token = await getAccessToken();
  if (!token) return { error: 'Your session has ended. Sign in again in another tab, then save.' };
  try {
    const result = await run(token);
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

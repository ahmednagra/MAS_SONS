'use client';
import { useSearchParams } from 'next/navigation';

/** Where an old or used sign-in link from an email ends up. */
export function LinkExpired() {
  if (useSearchParams().get('error') !== 'invalid_link') return null;
  return <p role="alert" className="mt-4 rounded-sm border border-accent/40 bg-surface p-3 text-sm text-ink">That sign-in link has expired or was already used. Sign in below, or ask for a new link.</p>;
}

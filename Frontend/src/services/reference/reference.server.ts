import { cacheLife, cacheTag } from 'next/cache';
import { assertOk, unwrap } from '@/lib/api-result';
import { serverApiClient } from '@/lib/server-api';
import { ENDPOINTS } from '@/services/api/endpoints';
import type { StaffTerm, Term, TermInput, TermKind } from '@/types/reference';

/** The list changes only at /admin/names, whose actions refresh the `reference` tag. */
export async function getTermsServer(): Promise<Term[]> {
  'use cache';
  cacheLife('days');
  cacheTag('reference');
  return unwrap(await serverApiClient.get<Term[]>(ENDPOINTS.REFERENCE.LIST));
}

export const getStaffTermsServer = async (kind: TermKind, authToken: string) =>
  unwrap(await serverApiClient.get<StaffTerm[]>(ENDPOINTS.REFERENCE.ADMIN_LIST(kind), authToken));

export const addTermServer = async (data: TermInput & { kind: TermKind; label_en: string }, authToken: string) =>
  unwrap(await serverApiClient.post<StaffTerm>(ENDPOINTS.REFERENCE.ADMIN_ADD, data, authToken));

export const updateTermServer = async (id: number, data: TermInput, authToken: string) =>
  unwrap(await serverApiClient.put<StaffTerm>(ENDPOINTS.REFERENCE.ADMIN_TERM(String(id)), data, authToken));

export const removeTermServer = async (id: number, authToken: string) =>
  assertOk(await serverApiClient.delete(ENDPOINTS.REFERENCE.ADMIN_TERM(String(id)), authToken));

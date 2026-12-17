import { env } from '@/lib/env';
import { unwrap } from '@/lib/api-result';
import { toQueryString } from '@/lib/query-string';
import { serverApiClient } from '@/lib/server-api';
import { ENDPOINTS } from '@/services/api/endpoints';
import type { FormChanges, LedgerEntry, LedgerListResponse, Trade } from '@/types/buying';
import type { AdminUnit } from '@/types/stock';

export const addUnitServer = async (data: FormChanges, authToken: string) =>
  unwrap(await serverApiClient.post<AdminUnit>(ENDPOINTS.BUYING.ADD_UNIT, data, authToken));

export const getTradeServer = async (unitId: number, authToken: string) =>
  unwrap(await serverApiClient.get<Trade>(ENDPOINTS.BUYING.TRADE(String(unitId)), authToken));

export const updateTradeServer = async (unitId: number, data: object, authToken: string) =>
  unwrap(await serverApiClient.patch<Trade>(ENDPOINTS.BUYING.TRADE(String(unitId)), data, authToken));

export const addCostServer = async (unitId: number, data: FormChanges, authToken: string) =>
  unwrap(await serverApiClient.post<Trade>(ENDPOINTS.BUYING.COSTS(String(unitId)), data, authToken));

export const removeCostServer = async (unitId: number, costId: number, authToken: string) =>
  unwrap(await serverApiClient.delete<Trade>(ENDPOINTS.BUYING.COST(String(unitId), String(costId)), authToken));

export const getLedgerServer = async (params: { start?: string; end?: string; cursor?: string }, authToken: string) =>
  unwrap(await serverApiClient.get<LedgerListResponse>(`${ENDPOINTS.BUYING.LEDGER}${toQueryString(params)}`, authToken));

export const correctLedgerServer = async (entryId: number, data: FormChanges, authToken: string) =>
  unwrap(await serverApiClient.post<LedgerEntry>(ENDPOINTS.BUYING.LEDGER_CORRECT(String(entryId)), data, authToken));

/** The CSV as FastAPI streams it. serverApiClient only reads JSON, hence the plain fetch. */
export const exportLedgerServer = (params: { start?: string; end?: string }, authToken: string) =>
  fetch(`${env.API_BASE_URL}/api/v0${ENDPOINTS.BUYING.LEDGER_EXPORT}${toQueryString(params)}`, {
    headers: { Authorization: `Bearer ${authToken}` },
    cache: 'no-store',
  });

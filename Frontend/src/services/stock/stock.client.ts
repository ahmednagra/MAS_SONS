import { nextjsApiClient } from '@/lib/nextjs-api';
import { unwrap } from '@/lib/api-result';
import { toQueryString } from '@/lib/query-string';
import { ENDPOINTS } from '@/services/api/endpoints';
import type { AdminStockSearchParams, StaffStockListResponse, StockFacets, StockListResponse, StockSearchParams } from '@/types/stock';

export const getStockList = async (params: StockSearchParams) =>
  unwrap(await nextjsApiClient.get<StockListResponse>(`/api/v0${ENDPOINTS.STOCK.LIST}${toQueryString(params)}`));

export const getAdminStockList = async (params: AdminStockSearchParams) =>
  unwrap(await nextjsApiClient.get<StaffStockListResponse>(`/api/v0${ENDPOINTS.STOCK.ADMIN_LIST}${toQueryString(params)}`));

/** Option counts that cascade from the given filters (same params as the list). */
export const getStockFacets = async (params: StockSearchParams) =>
  unwrap(await nextjsApiClient.get<StockFacets>(`/api/v0${ENDPOINTS.STOCK.FACETS}${toQueryString(params)}`));

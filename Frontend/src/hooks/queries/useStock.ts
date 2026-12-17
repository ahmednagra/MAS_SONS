'use client';
import { useQuery } from '@tanstack/react-query';
import { queryKeys, STALE_TIMES } from '@/lib/react-query';
import { getAdminStockList } from '@/services/stock/stock.client';
import { stockFacetsOptions, stockListOptions } from './stock-options';
import type { AdminStockSearchParams, StockFacets, StockSearchParams } from '@/types/stock';

export const useStockList = (params: StockSearchParams) => useQuery(stockListOptions(params));

/** Staff list. Always refetched on mount, so a status change on the unit page shows when you come back. */
export const useAdminStockList = (params: AdminStockSearchParams) =>
  useQuery({ queryKey: queryKeys.stock.adminList(params), queryFn: () => getAdminStockList(params), staleTime: STALE_TIMES.REALTIME });

export const useStockFacets = (params: StockSearchParams, initialData?: StockFacets) =>
  useQuery(stockFacetsOptions(params, initialData));

import { serverApiClient } from '@/lib/server-api';
import { assertOk, unwrap } from '@/lib/api-result';
import { toQueryString } from '@/lib/query-string';
import { ENDPOINTS } from '@/services/api/endpoints';
import type { AdminStockSearchParams, AdminUnit, StaffStockListResponse, StockFacets, StockListResponse, StockSearchParams, Unit, PhotoType, UnitCategory, UnitImage, UnitInsights, UnitStatusUpdate, UnitSummary } from '@/types/stock';

// Backend caps this batch at 50 ids (400s past that) — trim defensively so a caller
// with an unexpectedly large list (e.g. favorites) degrades instead of erroring.
const MAX_BY_IDS = 50;

export const searchStockServer = async (params: StockSearchParams) =>
  unwrap(await serverApiClient.get<StockListResponse>(`${ENDPOINTS.STOCK.LIST}${toQueryString(params)}`));

export async function getUnitBySlugServer(slug: string): Promise<Unit | null> {
  const result = await serverApiClient.get<Unit>(ENDPOINTS.STOCK.BY_SLUG(slug));
  if (result.status === 404) return null;
  return unwrap(result);
}

export async function getUnitInsightsServer(slug: string): Promise<UnitInsights | null> {
  const result = await serverApiClient.get<UnitInsights>(ENDPOINTS.STOCK.INSIGHTS(slug));
  if (result.status === 404) return null;
  return unwrap(result);
}

// Staff-only below: these return units buyers must not see, so never call them from a cached or public page.
export const searchAdminStockServer = async (params: AdminStockSearchParams, authToken: string) =>
  unwrap(await serverApiClient.get<StaffStockListResponse>(`${ENDPOINTS.STOCK.ADMIN_LIST}${toQueryString(params)}`, authToken));

export async function getAdminUnitBySlugServer(slug: string, authToken: string): Promise<AdminUnit | null> {
  const result = await serverApiClient.get<AdminUnit>(ENDPOINTS.STOCK.ADMIN_BY_SLUG(slug), authToken);
  if (result.status === 404) return null;
  return unwrap(result);
}

export const updateUnitStatusServer = async (id: number, data: UnitStatusUpdate, authToken: string) =>
  unwrap(await serverApiClient.patch<AdminUnit>(ENDPOINTS.STOCK.ADMIN_UPDATE_STATUS(String(id)), data, authToken));

export const updateUnitDetailsServer = async (id: number, data: object, authToken: string) =>
  unwrap(await serverApiClient.patch<AdminUnit>(ENDPOINTS.STOCK.ADMIN_UPDATE_DETAILS(String(id)), data, authToken));

export const updateUnitFeaturesServer = async (id: number, data: { add: number[]; remove: number[] }, authToken: string) =>
  unwrap(await serverApiClient.patch<AdminUnit>(ENDPOINTS.STOCK.ADMIN_FEATURES(String(id)), data, authToken));

export const addPhotoServer = async (id: number, photo: File, type: PhotoType, authToken: string) => {
  const body = new FormData();
  body.set('file', photo);
  body.set('photo_type', type);
  return unwrap(await serverApiClient.upload<UnitImage>('POST', ENDPOINTS.STOCK.ADMIN_PHOTOS(String(id)), body, authToken));
};

export const setPhotoTypeServer = async (id: number, photoId: number, type: PhotoType, authToken: string) =>
  unwrap(await serverApiClient.patch<UnitImage>(ENDPOINTS.STOCK.ADMIN_PHOTO(String(id), String(photoId)), { photo_type: type }, authToken));

export const reorderPhotosServer = async (id: number, imageIds: number[], authToken: string) =>
  unwrap(await serverApiClient.put<UnitImage[]>(ENDPOINTS.STOCK.ADMIN_PHOTO_ORDER(String(id)), { image_ids: imageIds }, authToken));

export const removePhotoServer = async (id: number, photoId: number, authToken: string) =>
  assertOk(await serverApiClient.delete(ENDPOINTS.STOCK.ADMIN_PHOTO(String(id), String(photoId)), authToken));

export const restorePhotoServer = async (id: number, photoId: number, authToken: string) =>
  unwrap(await serverApiClient.post<UnitImage>(ENDPOINTS.STOCK.ADMIN_PHOTO_RESTORE(String(id), String(photoId)), {}, authToken));

export const setSheetServer = async (id: number, sheet: File, authToken: string) => {
  const body = new FormData();
  body.set('file', sheet);
  return unwrap(await serverApiClient.upload<{ auction_sheet_url: string }>('PUT', ENDPOINTS.STOCK.ADMIN_SHEET(String(id)), body, authToken));
};

export const removeSheetServer = async (id: number, authToken: string) =>
  assertOk(await serverApiClient.delete(ENDPOINTS.STOCK.ADMIN_SHEET(String(id)), authToken));

export const getActiveStockCountServer = async () =>
  unwrap(await serverApiClient.get<{ count: number }>(ENDPOINTS.STOCK.COUNT)).count;

/** Facets scoped by a category or by any combination of list filters (counts cascade). */
export const getStockFacetsServer = async (scope?: UnitCategory | StockSearchParams) => {
  const params = typeof scope === 'string' ? { category: scope } : scope ?? {};
  return unwrap(await serverApiClient.get<StockFacets>(`${ENDPOINTS.STOCK.FACETS}${toQueryString(params)}`));
};

const SITEMAP_PAGE_SIZE = 100; // matches the backend's StockSearchParams.limit cap (le=100)

// There is no dedicated slugs-listing endpoint — GET /stock is the only enumerable source of
// every live unit's slug, bounded to 100/page, so this walks it with cursor pagination instead
// of a single large-limit call to a route that doesn't exist. In practice the catalog is far
// below one 50k sitemap shard, so `offset` is always 0 and this never over-fetches; it's written
// to still return the right slice if that ever changes, just not efficiently for offset > 0.
export async function getStockSlugsPageServer(params: { offset: number; limit: number }): Promise<Array<{ slug: string; updatedAt: string }>> {
  const results: Array<{ slug: string; updatedAt: string }> = [];
  let cursor: number | undefined;
  let skipped = 0;

  while (results.length < params.limit) {
    const page = await searchStockServer({ cursor, limit: SITEMAP_PAGE_SIZE });
    if (!page.items.length) break;
    for (const unit of page.items) {
      if (skipped < params.offset) {
        skipped++;
        continue;
      }
      results.push({ slug: unit.slug, updatedAt: unit.created_at });
      if (results.length >= params.limit) break;
    }
    if (page.next_cursor == null) break;
    cursor = page.next_cursor;
  }
  return results;
}

// FastAPI's `ids: list[int] = Query(...)` expects repeated keys (?ids=1&ids=2), not a
// comma-joined value — toQueryString's `.set()` can't express that, so this builds its own.
export async function getUnitsByIdsServer(ids: number[]): Promise<UnitSummary[]> {
  if (!ids.length) return [];
  const capped = ids.slice(0, MAX_BY_IDS);
  const query = capped.map((id) => `ids=${id}`).join('&');
  const result = await serverApiClient.get<StockListResponse>(`${ENDPOINTS.STOCK.BY_IDS}?${query}`);
  return unwrap(result).items;
}

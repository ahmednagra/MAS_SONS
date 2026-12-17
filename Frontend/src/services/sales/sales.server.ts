// Staff only: buyers' questions, quotes and orders.
import { unwrap } from '@/lib/api-result';
import { toQueryString } from '@/lib/query-string';
import { serverApiClient } from '@/lib/server-api';
import { ENDPOINTS } from '@/services/api/endpoints';
import type { OrderView, PaymentStatus, ShippingStatus, StaffOrder } from '@/types/orders';
import type { Incoterm, QuoteStatus, SendQuoteInput, StaffPage, StaffQuote } from '@/types/quote-requests';
import type { SourcingStatus, StaffSourcingRequest } from '@/types/sourcing-requests';

const { QUOTE_REQUESTS, SOURCING_REQUESTS, ORDERS } = ENDPOINTS;

async function one<T>(endpoint: string, authToken: string): Promise<T | null> {
  const result = await serverApiClient.get<T>(endpoint, authToken);
  return result.status === 404 ? null : unwrap(result);
}

export const getStaffQuotesServer = async (params: { status?: QuoteStatus; cursor?: number }, authToken: string) =>
  unwrap(await serverApiClient.get<StaffPage<StaffQuote, QuoteStatus>>(`${QUOTE_REQUESTS.ADMIN_LIST}${toQueryString(params)}`, authToken));
export const getStaffQuoteServer = (id: number, authToken: string) => one<StaffQuote>(QUOTE_REQUESTS.ADMIN_DETAIL(String(id)), authToken);
export const sendQuoteServer = async (id: number, data: SendQuoteInput, authToken: string) =>
  unwrap(await serverApiClient.post<StaffQuote>(QUOTE_REQUESTS.ADMIN_SEND(String(id)), data, authToken));
export const setQuoteClosedServer = async (id: number, data: { closed: boolean; reason?: string }, authToken: string) =>
  unwrap(await serverApiClient.patch<StaffQuote>(QUOTE_REQUESTS.ADMIN_CLOSED(String(id)), data, authToken));

export const getStaffSourcingListServer = async (params: { status?: SourcingStatus; cursor?: number }, authToken: string) =>
  unwrap(await serverApiClient.get<StaffPage<StaffSourcingRequest, SourcingStatus>>(`${SOURCING_REQUESTS.ADMIN_LIST}${toQueryString(params)}`, authToken));
export const getStaffSourcingServer = (id: number, authToken: string) => one<StaffSourcingRequest>(SOURCING_REQUESTS.ADMIN_DETAIL(String(id)), authToken);
export const setSourcingStatusServer = async (id: number, status: SourcingStatus, authToken: string) =>
  unwrap(await serverApiClient.patch<StaffSourcingRequest>(SOURCING_REQUESTS.ADMIN_STATUS(String(id)), { status }, authToken));
export const offerUnitServer = async (id: number, data: { unit_ref: string; destination_country?: string; incoterm?: Incoterm }, authToken: string) =>
  unwrap(await serverApiClient.post<StaffQuote>(SOURCING_REQUESTS.ADMIN_OFFER(String(id)), data, authToken));

export const getStaffOrdersServer = async (params: { view?: OrderView; cursor?: number }, authToken: string) =>
  unwrap(await serverApiClient.get<StaffPage<StaffOrder, OrderView>>(`${ORDERS.ADMIN_LIST}${toQueryString(params)}`, authToken));
export const getStaffOrderServer = (id: number, authToken: string) => one<StaffOrder>(ORDERS.ADMIN_DETAIL(String(id)), authToken);
export const createOrderServer = async (data: { quote_request_id: number; final_price_usd: number }, authToken: string) =>
  unwrap(await serverApiClient.post<StaffOrder>(ORDERS.ADMIN_CREATE, data, authToken));
export const setPaymentServer = async (id: number, data: { payment_status: PaymentStatus; expected_status: PaymentStatus; invoice_number?: string }, authToken: string) =>
  unwrap(await serverApiClient.patch<StaffOrder>(ORDERS.ADMIN_PAYMENT(String(id)), data, authToken));
export const setShippingServer = async (id: number, data: { shipping_status: ShippingStatus; expected_status: ShippingStatus }, authToken: string) =>
  unwrap(await serverApiClient.patch<StaffOrder>(ORDERS.ADMIN_SHIPPING(String(id)), data, authToken));
export const cancelOrderServer = async (id: number, reason: string, authToken: string) =>
  unwrap(await serverApiClient.post<StaffOrder>(ORDERS.ADMIN_CANCEL(String(id)), { reason }, authToken));

import type { OrderView, PaymentStatus, ShippingStatus } from '@/types/orders';
import type { Incoterm, QuoteItems, QuoteRequest, QuoteStatus } from '@/types/quote-requests';
import type { SourcingStatus } from '@/types/sourcing-requests';

export const INCOTERM_LABEL: Record<Incoterm, string> = { FOB: 'FOB', CFR: 'C&F', CIF: 'CIF' };

export const QUOTE_STATUSES = ['pending', 'quoted', 'closed'] as const satisfies readonly QuoteStatus[];
export const QUOTE_STATUS_LABEL: Record<QuoteStatus, string> = { pending: 'To answer', quoted: 'Quote sent', closed: 'Closed' };

export const SOURCING_STATUSES = ['pending', 'sourcing', 'found', 'closed'] as const satisfies readonly SourcingStatus[];
export const SOURCING_STATUS_LABEL: Record<SourcingStatus, string> = { pending: 'New', sourcing: 'Looking', found: 'Unit offered', closed: 'Closed' };
export const TIMEFRAME_LABEL: Record<string, string> = { this_month: 'This month', '1_3_months': 'In 1–3 months', '3_plus_months': 'Later than 3 months' };

export const ORDER_VIEWS = ['open', 'finished', 'cancelled'] as const satisfies readonly OrderView[];
export const ORDER_VIEW_LABEL: Record<OrderView, string> = { open: 'Open', finished: 'Finished', cancelled: 'Cancelled' };

/** In the order they happen; the same order as the API. */
export const PAYMENT_STEPS = ['pending_invoice', 'invoiced', 'deposit_paid', 'paid'] as const satisfies readonly PaymentStatus[];
export const PAYMENT_LABEL: Record<PaymentStatus, string> = { pending_invoice: 'No invoice yet', invoiced: 'Invoice sent', deposit_paid: 'Deposit received', paid: 'Paid in full' };
export const SHIPPING_STEPS = ['pending', 'booked', 'loaded', 'departed', 'arrived', 'customs_clearance', 'delivered'] as const satisfies readonly ShippingStatus[];
export const SHIPPING_LABEL: Record<ShippingStatus, string> = {
  pending: 'Not booked yet', booked: 'Booked on a vessel', loaded: 'Loaded', departed: 'Departed Japan', arrived: 'Arrived at port',
  customs_clearance: 'In customs clearance', delivered: 'Delivered',
};

export const QUOTE_ITEM_LABEL: Record<keyof QuoteItems, string> = {
  unit: 'Unit price (FOB)', freight: 'Ocean freight', insurance: 'Marine insurance', inspection: 'Inspection', documents: 'Documents and courier', other: 'Other',
};
export const QUOTE_ITEMS = Object.keys(QUOTE_ITEM_LABEL) as Array<keyof QuoteItems>;

/** Cents only when there are some: $10,000 but $1,450.50. */
export const formatMoney = (n: number) => `$${n.toLocaleString('en-US', { minimumFractionDigits: Number.isInteger(n) ? 0 : 2, maximumFractionDigits: 2 })}`;

export const unitName = (r: Pick<QuoteRequest, 'unit_year' | 'unit_make' | 'unit_model'>) => [r.unit_year, r.unit_make, r.unit_model].filter(Boolean).join(' ');

const DAY = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Asia/Tokyo' });
const MOMENT = new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Tokyo' });
export const formatDay = (iso: string) => DAY.format(new Date(iso));
export const formatMoment = (iso: string) => `${MOMENT.format(new Date(iso))} JST`;

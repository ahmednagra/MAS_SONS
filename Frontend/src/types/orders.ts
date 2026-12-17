// Mirrors the backend API shape exactly (app/Schemas/order.py) — snake_case, no case-mapping layer.
import type { Incoterm } from './quote-requests';
import type { UnitStatus } from './stock';

export type PaymentStatus = 'pending_invoice' | 'invoiced' | 'deposit_paid' | 'paid';
export type ShippingStatus = 'pending' | 'booked' | 'loaded' | 'departed' | 'arrived' | 'customs_clearance' | 'delivered';
export type OrderView = 'open' | 'finished' | 'cancelled';

export interface Order {
  id: number;
  quote_request_id?: number | null;
  sourcing_request_id?: number | null;
  unit_id: number;
  user_id?: number | null;
  contact_name: string;
  contact_email: string;
  final_price_usd: number;
  incoterm: Incoterm;
  destination_country: string;
  destination_name?: string | null;
  invoice_number?: string | null;
  payment_status: PaymentStatus;
  shipping_status: ShippingStatus;
  shipping_status_updated_at?: string | null;
  cancelled_at?: string | null;
  created_at: string;
  /** On the order itself, because a sold unit is no longer in the public catalog. */
  unit_make?: string | null;
  unit_model?: string | null;
  unit_year?: number | null;
  /** Only when one order is read, not in lists. */
  fulfillment_details?: OrderFulfillmentDetailResponse | null;
}

// StaffOrderResponse — staff only.
export interface StaffOrder extends Order {
  contact_whatsapp?: string | null;
  unit_slug: string;
  unit_status: UnitStatus;
  cancel_reason?: string | null;
  /** Another buyer has paid for this unit. */
  unit_taken: boolean;
}

export interface OrderFulfillmentDetailInput {
  consignee_name: string;
  consignee_phone: string;
  shipping_address_line1: string;
  shipping_address_line2?: string | null;
  shipping_city: string;
  shipping_state_province?: string | null;
  shipping_postal_code?: string | null;
}

export interface OrderFulfillmentDetailResponse extends OrderFulfillmentDetailInput {
  id: number;
  identity_document_type?: string | null;
  identity_document_url?: string | null;
  identity_verified_at?: string | null;
}

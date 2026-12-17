import type { UnitCategory, UnitStatus } from './stock';

// Mirrors app/Schemas/quote_request.py — snake_case, no case-mapping layer.
export type Incoterm = 'FOB' | 'CFR' | 'CIF';
export type QuoteStatus = 'pending' | 'quoted' | 'closed';

/** US dollars. Lines that don't apply are 0. The API works out the total. */
export interface QuoteItems {
  unit: number;
  freight: number;
  insurance: number;
  inspection: number;
  documents: number;
  other: number;
}

// QuoteRequestCreate
export interface CreateQuoteRequest {
  unit_id: number;
  contact_name: string;
  contact_email: string;
  contact_whatsapp?: string | null;
  /** ISO 3166-1 alpha-2 — must exist in `destinations` (FK) */
  destination_country: string;
  incoterm: Incoterm;
  notes?: string | null;
}

// QuoteRequestResponse
export interface QuoteRequest {
  id: number;
  unit_id: number;
  user_id?: number | null;
  contact_name: string;
  contact_email: string;
  contact_whatsapp?: string | null;
  destination_country: string;
  destination_name?: string | null;
  incoterm: Incoterm;
  status: QuoteStatus;
  quoted_price_usd?: number | null;
  quoted_at?: string | null;
  quote_items?: QuoteItems | null;
  quote_message?: string | null;
  quote_valid_until?: string | null;
  notes?: string | null;
  created_at: string;
  unit_make?: string | null;
  unit_model?: string | null;
  unit_year?: number | null;
}

// StaffQuoteResponse — staff only.
export interface StaffQuote extends QuoteRequest {
  unit_slug: string;
  unit_status: UnitStatus;
  unit_category: UnitCategory;
  unit_price_usd?: number | null;
  unit_port?: string | null;
  quoted_by_name?: string | null;
  close_reason?: string | null;
  sourcing_request_id?: number | null;
  order_id?: number | null;
  /** Another buyer has paid for this unit. */
  unit_taken: boolean;
}

export interface StaffPage<T, K extends string> {
  items: T[];
  next_cursor?: number | null;
  /** How many there are of each kind. A kind with none may be missing. */
  counts: Partial<Record<K, number>>;
}

export interface SendQuoteInput {
  items: Partial<QuoteItems>;
  message: string | null;
  valid_days: number;
  /** The answer on screen when the form was opened; the API answers 409 if a colleague has sent another. */
  previous_quoted_at: string | null;
}

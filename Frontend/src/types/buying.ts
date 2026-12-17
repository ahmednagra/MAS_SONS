// Mirrors app/Schemas/buying.py. Staff only: never pass these to a public page or a cached function.
import type { BuybackLead } from './buyback-leads';

export type Channel = 'line' | 'phone' | 'web' | 'walk_in' | 'referral' | 'auction' | 'other';
export type IdentityMethod =
  | 'drivers_license' | 'my_number_card' | 'residence_card' | 'other_document' | 'signed_statement' | 'third_party_inquiry';
export type CostCategory = 'transport' | 'repair' | 'inspection' | 'auction_fee' | 'recycling_fee' | 'storage' | 'export' | 'other';

export interface Party {
  id: number;
  kind: 'individual' | 'company';
  name: string;
  contact_name?: string | null;
  phone?: string | null;
  email?: string | null;
  line_id?: string | null;
  address?: string | null;
  occupation?: string | null;
  date_of_birth?: string | null;
  invoice_number?: string | null;
}

export interface UnitCost {
  id: number;
  category: CostCategory;
  amount_jpy: number;
  incurred_on: string;
  note?: string | null;
}

export interface Trade {
  unit_id: number;
  seller?: Party | null;
  channel?: Channel | null;
  asking_price_jpy?: number | null;
  offer_price_jpy?: number | null;
  purchase_price_jpy?: number | null;
  purchased_on?: string | null;
  collected_on?: string | null;
  identity_method?: IdentityMethod | null;
  sale_price_jpy?: number | null;
  /** True once bought: those facts are in the ledger and change only through a correction there. */
  purchase_locked: boolean;
  /** What the seller sent, if they used the website. */
  enquiry?: BuybackLead | null;
  costs: UnitCost[];
  costs_total_jpy: number;
  total_cost_jpy?: number | null;
  profit_jpy?: number | null;
}

export interface LedgerEntry {
  id: number;
  unit_id: number;
  entry_type: 'purchase' | 'sale';
  transaction_date: string;
  item_type: string;
  quantity: number;
  features: string;
  party_name?: string | null;
  party_address?: string | null;
  party_occupation?: string | null;
  party_age?: number | null;
  identity_method?: IdentityMethod | null;
  price_jpy?: number | null;
  corrects_entry_id?: number | null;
  correction_reason?: string | null;
  corrected_by_entry_id?: number | null;
  created_at: string;
}

export interface LedgerListResponse {
  items: LedgerEntry[];
  next_cursor?: number | null;
}

/** Form values as typed. FastAPI converts and validates them, so no second set of rules lives here. */
export type FormChanges = Record<string, string | null>;

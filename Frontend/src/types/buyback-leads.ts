// Mirrors app/Schemas/buyback_lead.py — snake_case, no case-mapping layer.
export interface BuybackLeadPhoto {
  id: number;
  url: string;
  sort_order: number;
}

// BuybackLeadReceipt — all the public form gets back.
export interface BuybackLeadReceipt {
  reference: number;
}

// BuybackLeadResponse — buying staff only.
export interface BuybackLead {
  id: number;
  unit_id?: number | null;
  name: string;
  phone: string;
  vehicle_or_equipment_description: string;
  location?: string | null;
  is_movable?: boolean | null;
  status: 'new' | 'contacted' | 'closed';
  created_at: string;
  photos: BuybackLeadPhoto[];
}

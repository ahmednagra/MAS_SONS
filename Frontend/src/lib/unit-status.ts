import type { UnitStatus } from '@/types/stock';

/** Lifecycle order; mirrors UnitStatus in Backend/app/Utils/Enums.py. The allowed moves come from the API. */
export const UNIT_STATUSES: UnitStatus[] = [
  'offered', 'valued', 'declined', 'purchased', 'draft', 'available', 'reserved', 'sold', 'unavailable', 'archived',
];

export const UNIT_STATUS_LABEL: Record<UnitStatus, string> = {
  offered: 'Offered',
  valued: 'Valued',
  declined: 'Declined',
  purchased: 'Purchased',
  draft: 'Draft',
  available: 'Available',
  reserved: 'Reserved',
  sold: 'Sold',
  unavailable: 'Unavailable',
  archived: 'Archived',
};

export const UNIT_STATUS_MEANING: Record<UnitStatus, string> = {
  offered: 'A seller has contacted us. We have not given a price yet.',
  valued: 'We have given the seller a price.',
  declined: 'We passed, or the seller refused our price.',
  purchased: 'We own it. Not collected yet.',
  draft: 'In the yard, being prepared and photographed.',
  available: 'On the website, open for quotes.',
  reserved: 'On the website, marked as reserved for a buyer.',
  sold: 'Sold. Taken off the website.',
  unavailable: 'Taken off the website for now.',
  archived: 'Closed and kept for the record.',
};

export const isPublicStatus = (status: UnitStatus) => status === 'available' || status === 'reserved';
export const isFinalStatus = (status: UnitStatus) => status === 'declined' || status === 'sold' || status === 'archived';
export const isUnitStatus = (value: string | null): value is UnitStatus => UNIT_STATUSES.includes(value as UnitStatus);

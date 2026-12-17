// Mirrors app/Schemas/reference.py.
import type { UnitCategory } from './stock';

export type TermKind = 'make' | 'model' | 'body_type' | 'fuel_type' | 'drivetrain' | 'port';

/** One name in both languages. Units store label_en. */
export interface Term {
  kind: TermKind;
  label_en: string;
  label_ja?: string | null;
  /** null: used for vehicles and equipment. */
  category?: UnitCategory | null;
}

// StaffTermResponse — staff only.
export interface StaffTerm extends Term {
  id: number;
  other_names: string[];
  units: number;
}

export interface TermInput {
  label_ja: string | null;
  category: UnitCategory | null;
  other_names: string[];
}

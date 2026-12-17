import type { Term, TermKind } from '@/types/reference';
import type { UnitCategory } from '@/types/stock';

export const TERM_KINDS = ['make', 'model', 'body_type', 'fuel_type', 'drivetrain', 'port'] as const satisfies readonly TermKind[];

export const TERM_KIND_LABEL: Record<TermKind, string> = {
  make: 'Makes', model: 'Models', body_type: 'Body types', fuel_type: 'Fuels', drivetrain: 'Drivetrains', port: 'Ports',
};

export const bothNames = (term: Term) => (term.label_ja ? `${term.label_en} (${term.label_ja})` : term.label_en);

export const termsOf = (terms: Term[], kind: TermKind, category?: UnitCategory) =>
  terms.filter((t) => t.kind === kind && (!category || !t.category || t.category === category));

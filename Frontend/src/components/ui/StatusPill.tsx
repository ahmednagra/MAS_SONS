import { UNIT_STATUS_LABEL } from '@/lib/unit-status';
import type { UnitStatus } from '@/types/stock';

export function StatusPill({ status }: { status: UnitStatus }) {
  return (
    <p className="inline-flex w-fit items-center gap-1.5 rounded-sm border border-line px-3 py-1.5 text-sm font-medium text-ink">
      <span className={`h-1.5 w-1.5 rounded-full ${status === 'available' ? 'bg-accent' : 'bg-sub'}`} aria-hidden />
      {UNIT_STATUS_LABEL[status]}
    </p>
  );
}

import { featureGroups } from '@/lib/features';
import type { Feature } from '@/types/stock';

/** Full controlled vocabulary with the unit's confirmed items ticked — a buyer sees
 *  what is *not* fitted as clearly as what is, which competitor listings hide. */
export function EquipmentMatrix({ confirmed, catalog }: { confirmed: Feature[]; catalog: Feature[] }) {
  const all = catalog.length ? catalog : confirmed;
  const confirmedIds = new Set(confirmed.filter((f) => all.some((a) => a.id === f.id)).map((f) => f.id));
  // A wall of empty boxes would read as "has nothing" when really nobody has checked.
  if (!confirmedIds.size) return null;
  const groups = featureGroups(all);

  return (
    <section aria-labelledby="equipment-heading" data-reveal>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="equipment-heading" className="text-2xl font-semibold tracking-tight text-ink">Equipment</h2>
        <p className="text-sm text-sub"><span className="font-semibold text-ink">{confirmedIds.size}</span> of {all.length} confirmed</p>
      </div>
      <div className="mt-4 grid gap-4 md:grid-cols-2">
        {groups.map((g) => (
          <div key={g.category} className="rounded-sm border border-line bg-surface p-4">
            <h3 className="text-[11px] font-semibold uppercase tracking-wider text-sub">{g.label}</h3>
            <ul className="mt-3 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
              {g.items.map((f) => {
                const on = confirmedIds.has(f.id);
                return (
                  <li key={f.id} className={`flex items-center gap-2 rounded-sm px-2 py-1.5 text-sm ${on ? 'bg-accent/10 font-medium text-ink' : 'text-sub'}`}>
                    {on ? (
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--color-accent)" strokeWidth="3" aria-hidden><path d="M5 13l4 4L19 7" /></svg>
                    ) : (
                      <span className="inline-block h-[14px] w-[14px] rounded-sm border border-line" aria-hidden />
                    )}
                    <span>{f.name}</span>
                    <span className="sr-only">{on ? ' — confirmed' : ' — not confirmed'}</span>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-sub">Ticked items are confirmed for this unit. Unticked items are not fitted or not yet verified — ask and we will check before you commit.</p>
    </section>
  );
}

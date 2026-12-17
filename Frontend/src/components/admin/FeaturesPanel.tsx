'use client';
import { useState, useTransition, type FormEvent } from 'react';
import { saveFeatures } from '@/app/(storefront)/(app)/admin/buying-actions';
import { Card } from '@/components/ui';
import { featureGroups } from '@/lib/features';
import { sectionId } from '@/lib/photos';
import type { AdminUnit } from '@/types/stock';
import { SaveBar } from './fields';

export function FeaturesPanel({ unit }: { unit: AdminUnit }) {
  const saved = new Set(unit.features.map((f) => f.id));
  // Only the boxes changed here, so a colleague's changes to other boxes show through and aren't undone.
  const [changes, setChanges] = useState<ReadonlyMap<number, boolean>>(new Map());
  const [outcome, setOutcome] = useState<{ error?: string; message?: string }>({});
  const [pending, startTransition] = useTransition();
  const isOn = (id: number) => changes.get(id) ?? saved.has(id);
  const count = unit.feature_catalog.filter((f) => isOn(f.id)).length;

  function toggle(id: number, on: boolean) {
    setOutcome({});
    setChanges((current) => {
      const next = new Map(current);
      if (on === saved.has(id)) next.delete(id);
      else next.set(id, on);
      return next;
    });
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    const ids = (on: boolean) => [...changes].filter(([, value]) => value === on).map(([id]) => id);
    if (!changes.size) return setOutcome({ message: 'No changes to save' });
    startTransition(async () => {
      const result = await saveFeatures(unit.id, { add: ids(true), remove: ids(false) })
        .catch(() => ({ error: 'The connection was lost. Your ticks are still here. Check it and save again.' }));
      startTransition(() => {
        if (result.error) return setOutcome({ error: result.error });
        setChanges(new Map());
        setOutcome({ message: 'Features saved' });
      });
    });
  }

  return (
    <Card id={sectionId('features', unit.slug)} className="scroll-mt-24">
      <h2 className="text-lg font-semibold text-ink">Features<span className="ml-2 text-sm font-normal text-sub">{count} ticked</span></h2>
      <p className="mt-1 max-w-prose text-sm text-sub">Tick only what you’ve checked is there. Buyers see ticked items as confirmed.</p>
      <form onSubmit={onSubmit} className="mt-4 flex flex-col gap-5">
        {featureGroups(unit.feature_catalog).map((group) => (
          <fieldset key={group.category} disabled={pending}>
            <legend className="text-xs font-semibold uppercase tracking-wider text-sub">{group.label}</legend>
            <div className="mt-1 grid gap-x-6 sm:grid-cols-2 lg:grid-cols-3">
              {group.items.map((f) => (
                <label key={f.id} className="flex min-h-11 cursor-pointer items-center gap-3 text-sm text-ink">
                  <input
                    type="checkbox" checked={isOn(f.id)} onChange={(e) => toggle(f.id, e.target.checked)}
                    className="h-5 w-5 flex-none accent-accent focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
                  />
                  <span className="min-w-0">
                    {f.name}
                    {f.name_ja && f.name_ja !== f.name && <span lang="ja" className="ml-2 text-sub">{f.name_ja}</span>}
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
        ))}
        <SaveBar label="Save features" pending={pending} outcome={outcome} />
      </form>
    </Card>
  );
}

'use client';
import { saveUnitDetails } from '@/app/(storefront)/(app)/admin/buying-actions';
import { Card, FormField } from '@/components/ui';
import { sectionId } from '@/lib/photos';
import type { AdminUnit } from '@/types/stock';
import { FieldGrid, SaveBar, SelectField, TextField } from './fields';
import { useAdminForm } from './useAdminForm';

const GRADES = Object.fromEntries(['5', '4.5', '4', '3.5', '3', 'R', 'RA'].map((g) => [g, g]));

export function UnitDetailsForm({ unit }: { unit: AdminUnit }) {
  const { onSubmit, pending, outcome } = useAdminForm((changes) => saveUnitDetails(unit.id, unit.slug, changes), { initial: unit, done: 'Details saved' });
  const text = (name: keyof AdminUnit) => ({ name, defaultValue: String(unit[name] ?? '') });

  return (
    <Card id={sectionId('details', unit.slug)} className="scroll-mt-24">
      <h2 className="text-lg font-semibold text-ink">Listing details</h2>
      <p className="mt-1 text-sm text-sub">What buyers see on the website. Fields marked * are needed before you can publish.</p>
      <form onSubmit={onSubmit} className="mt-4 flex flex-col gap-4">
        <FieldGrid>
          <SelectField label="Type" name="category" defaultValue={unit.category} options={{ vehicle: 'Vehicle', equipment: 'Heavy equipment' }} empty={null} />
          <TextField label="Make" {...text('make')} required />
          <TextField label="Model" {...text('model')} required />
          <TextField label="Year *" {...text('year')} inputMode="numeric" />
          <TextField label="Body type *" {...text('body_type')} />
          <TextField label="Chassis or serial no. *" {...text('chassis_number')} />
          <TextField label="Price (US$) *" {...text('price_usd')} inputMode="decimal" />
          <TextField label="Port *" {...text('port')} />
          <SelectField label="Grade *" name="auction_grade" defaultValue={unit.auction_grade ?? ''} options={GRADES} />
          <SelectField label="Repair history (修復歴) *" name="repair_history" defaultValue={String(unit.repair_history ?? '')} options={{ false: 'None', true: 'Has been repaired' }} empty="Not checked yet" />
          <TextField label="Mileage (km)" {...text('mileage_km')} inputMode="numeric" />
          <TextField label="Operating hours" {...text('operating_hours')} inputMode="numeric" />
          <SelectField label="Steering" name="steering_position" defaultValue={unit.steering_position ?? ''} options={{ RHD: 'Right-hand drive', LHD: 'Left-hand drive' }} />
          <SelectField label="Owners" name="one_owner" defaultValue={String(unit.one_owner ?? '')} options={{ true: 'One owner', false: 'More than one' }} empty="Not known" />
          <TextField label="Engine" {...text('engine')} />
          <TextField label="Engine size (cc)" {...text('displacement_cc')} inputMode="numeric" />
          <TextField label="Drivetrain" {...text('drivetrain')} />
          <TextField label="Fuel" {...text('fuel_type')} />
          <TextField label="Transmission" {...text('transmission')} />
          <TextField label="Colour" {...text('color')} />
        </FieldGrid>
        <FormField label="Description *">
          <textarea
            name="description" defaultValue={unit.description ?? ''} rows={4} maxLength={5000}
            className="rounded-sm border border-line bg-surface px-3 py-2 text-sm text-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
          />
        </FormField>
        <SaveBar label="Save details" pending={pending} outcome={outcome} />
      </form>
    </Card>
  );
}

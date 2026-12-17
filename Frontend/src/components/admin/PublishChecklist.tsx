import { Card } from '@/components/ui';
import { sectionId } from '@/lib/photos';
import type { AdminUnit } from '@/types/stock';

const BEFORE_PUBLISHING = ['purchased', 'draft', 'unavailable'];

/** What stands between this unit and the website. The API decides what is required; the rest is advice. */
export function PublishChecklist({ unit }: { unit: AdminUnit }) {
  if (!BEFORE_PUBLISHING.includes(unit.status)) return null;
  const vehicle = unit.category === 'vehicle';
  const link = (section: Parameters<typeof sectionId>[0]) => `#${sectionId(section, unit.slug)}`;
  const advice = [
    unit.images.length === 0 && { href: link('photos'), text: 'Photos. Without them buyers see an empty frame.' },
    !unit.images.some((i) => i.photo_type === 'odometer') && { href: link('photos'), text: `A photo of the ${vehicle ? 'odometer' : 'hour meter'}, with its type set to Odometer.` },
    (vehicle ? unit.mileage_km : unit.operating_hours) == null && { href: link('details'), text: `${vehicle ? 'Mileage' : 'Operating hours'}. Buyers see “Confirm on request” until it’s filled in.` },
    unit.features.length === 0 && { href: link('features'), text: 'Features, such as air conditioning.' },
    !unit.auction_sheet_url && { href: link('sheet'), text: 'The inspection sheet.' },
  ].filter((a) => a !== false);
  const ready = unit.missing_to_publish.length === 0;

  return (
    <Card>
      <h2 className="text-lg font-semibold text-ink">{ready ? 'Ready to publish' : 'Before you can publish'}</h2>
      {ready ? (
        <p className="mt-1 text-sm text-sub">
          {unit.status === 'purchased' ? 'Every required detail is filled in. Move it to draft when it arrives, then to available.' : 'Every required detail is filled in. Move it to available to put it on the website.'}
        </p>
      ) : (
        <p className="mt-2 max-w-prose text-sm text-ink">
          <a href={link('details')} className="font-semibold text-accent underline underline-offset-2">Fill in</a>: {unit.missing_to_publish.join(', ')}.
        </p>
      )}
      {advice.length > 0 && (
        <>
          <h3 className="mt-4 text-sm font-semibold text-ink">Worth adding</h3>
          <ul className="mt-1 list-disc pl-5 text-sm text-ink marker:text-sub">
            {advice.map((a) => <li key={a.text}><a href={a.href} className="underline decoration-line underline-offset-2 hover:decoration-ink">{a.text}</a></li>)}
          </ul>
        </>
      )}
    </Card>
  );
}

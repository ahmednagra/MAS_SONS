import Image from 'next/image';
import { Card } from '@/components/ui';
import type { BuybackLead } from '@/types/buyback-leads';

const DATE = new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Tokyo' });

/** What the seller sent through the Japanese website, untouched. */
export function EnquiryCard({ enquiry }: { enquiry: BuybackLead }) {
  const facts = [
    ['Name', enquiry.name],
    ['Phone', <a key="tel" href={`tel:${enquiry.phone.replace(/[^\d+]/g, '')}`} className="underline underline-offset-2">{enquiry.phone}</a>],
    ['Location', enquiry.location ?? 'Not given'],
    ['Can it be moved?', enquiry.is_movable == null ? 'Not given' : enquiry.is_movable ? 'Yes' : 'No'],
  ] as const;
  return (
    <Card>
      <h2 className="text-lg font-semibold text-ink">Website enquiry {enquiry.id}</h2>
      <p className="mt-1 text-sm text-sub">Received {DATE.format(new Date(enquiry.created_at))} JST</p>
      <p lang="ja" className="mt-4 max-w-prose whitespace-pre-line break-words text-sm leading-relaxed text-ink">{enquiry.vehicle_or_equipment_description}</p>
      <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 text-sm sm:grid-cols-4">
        {facts.map(([label, value]) => (
          <div key={label} className="min-w-0">
            <dt className="text-xs text-sub">{label}</dt>
            <dd className="break-words text-ink">{value}</dd>
          </div>
        ))}
      </dl>
      {enquiry.photos.length > 0 && (
        <ul className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {enquiry.photos.map((p, i) => (
            <li key={p.id}>
              <a href={p.url} target="_blank" rel="noopener noreferrer" className="relative block aspect-[4/3] overflow-hidden rounded-sm bg-paper focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent">
                <Image src={p.url} alt={`Seller's photo ${i + 1}`} fill unoptimized className="object-cover" />
              </a>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

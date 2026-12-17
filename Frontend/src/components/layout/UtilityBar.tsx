import Link from 'next/link';
import { SITE, telHref, whatsappHref } from '@/config/site';
import { JapanClock } from './JapanClock';
import { DestinationPicker } from './DestinationPicker';
import type { Destination } from '@/types/destinations';

/**
 * Thin line above the header: where we are, when we answer, how to reach us, and
 * the two things an international buyer sets once — destination port and language.
 */
export function UtilityBar({ destinations }: { destinations: Destination[] }) {
  return (
    <section aria-label="Port and contact" className="border-b border-line bg-surface text-xs text-sub">
      <div className="mx-auto flex min-h-[34px] max-w-[1200px] flex-wrap items-center gap-x-5 gap-y-1 px-4 py-1">
        <span className="hidden sm:inline"><JapanClock /></span>
        <span className="hidden sm:inline">USD pricing · FOB, C&amp;F or CIF to your port</span>

        <div className="flex w-full items-center justify-between gap-x-5 sm:ml-auto sm:w-auto sm:justify-start">
          {SITE.phone && (
            <a href={telHref(SITE.phone)} className="hidden font-medium text-ink md:inline">{SITE.phone}</a>
          )}
          {SITE.whatsapp && (
            <a href={whatsappHref(SITE.whatsapp)} target="_blank" rel="noopener" className="font-medium text-ink">
              WhatsApp
            </a>
          )}
          {SITE.email && (
            <a href={`mailto:${SITE.email}`} className="hidden font-medium text-ink lg:inline">{SITE.email}</a>
          )}
          <DestinationPicker destinations={destinations} />
          <Link href={SITE.jpSiteHref} hrefLang="ja" className="whitespace-nowrap font-medium text-ink underline-offset-4 hover:underline">
            Sell to us (Japanese)
          </Link>
        </div>
      </div>
    </section>
  );
}

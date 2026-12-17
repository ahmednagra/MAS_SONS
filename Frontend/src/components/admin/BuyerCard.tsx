import type { ReactNode } from 'react';
import { Card } from '@/components/ui';
import { whatsappHref } from '@/config/site';

const LINK = 'font-medium text-ink underline underline-offset-2';

/** Who is asking and how to reach them, then whatever facts the page adds. */
export function BuyerCard({ name, email, whatsapp, subject, facts, message, children }: {
  name: string;
  email: string;
  whatsapp?: string | null;
  /** Subject of an email started from here. */
  subject: string;
  facts: Array<[label: string, value: ReactNode]>;
  message?: string | null;
  children?: ReactNode;
}) {
  // WhatsApp needs the country code. Without one the number is shown, but not as a link that would open a stranger's chat.
  const international = whatsapp?.trim().match(/^(\+|00)/) ? whatsapp.replace(/\D/g, '').replace(/^00/, '') : null;
  return (
    <Card>
      <h2 className="text-lg font-semibold text-ink">{name}</h2>
      <p className="mt-1 flex flex-wrap gap-x-5 gap-y-1 text-sm">
        <a href={`mailto:${email}?subject=${encodeURIComponent(subject)}`} className={`${LINK} break-all`}>{email}</a>
        {whatsapp && (international
          ? <a href={whatsappHref(international)} target="_blank" rel="noopener noreferrer" className={LINK}>WhatsApp {whatsapp}</a>
          : <span className="text-ink">WhatsApp {whatsapp}</span>)}
      </p>
      {message && <p className="mt-4 max-w-prose whitespace-pre-line break-words border-l-2 border-line pl-3 text-sm leading-relaxed text-ink">{message}</p>}
      <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 text-sm sm:grid-cols-3 lg:grid-cols-4">
        {facts.map(([label, value]) => (
          <div key={label} className="min-w-0"><dt className="text-xs text-sub">{label}</dt><dd className="break-words text-ink">{value}</dd></div>
        ))}
      </dl>
      {children}
    </Card>
  );
}

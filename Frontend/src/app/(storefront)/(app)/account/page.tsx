import type { Metadata } from 'next';
import Link from 'next/link';
import { Suspense } from 'react';
import { getCurrentUser } from '@/lib/get-current-user';

export const metadata: Metadata = { title: 'Your account — M.A.S & SONS' };

const SECTIONS = [
  { href: '/account/favorites', title: 'Favorites', text: 'Units you saved with the heart.' },
  { href: '/account/saved-searches', title: 'Saved searches', text: 'Run a search again with one click.' },
  { href: '/account/quotes', title: 'Quotes', text: 'Prices you asked for, and our answers.' },
  { href: '/account/orders', title: 'Orders', text: 'Payment, shipping and documents for what you bought.' },
];

async function WelcomeHeading() {
  const user = await getCurrentUser();
  return <h1 className="text-2xl font-semibold tracking-tight text-ink">Welcome back{user ? `, ${user.full_name}` : ''}</h1>;
}

export default function AccountPage() {
  return (
    <div>
      <Suspense fallback={<h1 className="text-2xl font-semibold tracking-tight text-ink">Welcome back</h1>}>
        <WelcomeHeading />
      </Suspense>
      <ul className="mt-6 grid gap-3 sm:grid-cols-2">
        {SECTIONS.map((s) => (
          <li key={s.href}>
            <Link href={s.href} className="block h-full rounded-sm border border-line bg-surface p-5 transition hover:border-ink">
              <span className="font-semibold text-ink">{s.title}</span>
              <span className="mt-1 block text-sm text-sub">{s.text}</span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

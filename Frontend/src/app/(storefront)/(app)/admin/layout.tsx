import Link from 'next/link';
import { Suspense } from 'react';
import { redirect } from 'next/navigation';
import { NotificationBell } from '@/components/account/NotificationBell';
import { isBuyingStaff } from '@/lib/buying';
import { getCurrentUser } from '@/lib/get-current-user';

// Reads the session cookie, so it stays out of the layout's top level and behind
// Suspense rather than blocking {children} along with it
// (docs/authentication-with-cache-components.md). UI-level gate only — every admin
// route the backend exposes is independently enforced by `require_staff` there.
async function StaffGate({ children }: { children: React.ReactNode }) {
  const user = await getCurrentUser();
  if (!user || user.user_type !== 'staff') redirect('/login');
  const links = [
    { href: '/admin/stock', label: 'Stock' },
    { href: '/admin/stock?status=offered', label: 'Offers' },
    { href: '/admin/stock/new', label: 'Add a unit' },
    { href: '/admin/quotes', label: 'Quotes' },
    { href: '/admin/sourcing', label: 'Sourcing' },
    { href: '/admin/orders', label: 'Orders' },
    ...(isBuyingStaff(user) ? [{ href: '/admin/ledger', label: 'Dealer ledger' }, { href: '/admin/names', label: 'Names' }] : []),
  ];
  return (
    <>
      <div className="mb-8 flex items-start justify-between gap-4 border-b border-line pb-3 print:hidden">
        <nav aria-label="Staff" className="flex flex-wrap gap-x-6 gap-y-1 text-sm font-medium">
          {links.map((l) => <Link key={l.href} href={l.href} className="inline-flex min-h-9 items-center text-ink hover:text-accent">{l.label}</Link>)}
        </nav>
        <NotificationBell />
      </div>
      {children}
    </>
  );
}

function AdminSkeleton() {
  return <div className="h-64 animate-pulse rounded-sm bg-surface" />;
}

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <main className="mx-auto max-w-[1200px] px-4 py-8 sm:py-10">
      <Suspense fallback={<AdminSkeleton />}>
        <StaffGate>{children}</StaffGate>
      </Suspense>
    </main>
  );
}

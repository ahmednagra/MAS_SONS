import { Suspense } from 'react';
import Link from 'next/link';
import { Brand } from '@/components/layout/Brand';
import { DesktopNav, MobileMenu, type NavItem } from '@/components/layout/PrimaryNav';
import { SITE, telHref } from '@/config/site';
import { getCurrentUser } from '@/lib/get-current-user';
import { ThemeToggle } from '@/components/layout/ThemeToggle';

const NAV: NavItem[] = [
  { label: 'Vehicles', href: '/vehicles' },
  { label: 'Equipment', href: '/equipment' },
  { label: 'Shipping', href: '/shipping' },
  { label: 'Verification', href: '/verification' },
  { label: 'How It Works', href: '/how-it-works' },
  { label: 'FAQ', href: '/faq' },
];
const MENU: NavItem[] = [{ label: 'All stock', href: '/stock' }, ...NAV, { label: 'Your account', href: '/account' }];

// Isolated behind Suspense: reading the session cookie makes this one slot dynamic
// without pulling the rest of the (statically prerendered) header/page along with it.
async function AccountLink() {
  const user = await getCurrentUser();
  return user ? (
    <>
      {user.user_type === 'staff' && <Link href="/admin/stock" className="whitespace-nowrap text-sm font-semibold text-ink underline-offset-4 hover:underline">Staff</Link>}
      <Link href="/account" className="hidden whitespace-nowrap text-sm font-medium text-ink underline-offset-4 hover:underline sm:inline">
        {user.full_name.split(' ')[0]}
      </Link>
    </>
  ) : (
    <Link href="/login" className="hidden whitespace-nowrap text-sm font-medium text-sub sm:inline">Sign in</Link>
  );
}

export function Header() {
  return (
    <header className="sticky top-0 z-40 border-b border-line bg-paper/95 backdrop-blur supports-[backdrop-filter]:bg-paper/90">
      <div className="mx-auto flex min-h-16 max-w-[1200px] items-center gap-x-5 px-4 lg:min-h-[68px]">
        <Brand />
        <span aria-hidden className="hidden h-8 w-px bg-line lg:block" />
        <nav aria-label="Primary" className="hidden flex-1 gap-5 lg:flex">
          {/* usePathname is request data on routes with parameters, so it streams in behind the same links. */}
          <Suspense fallback={NAV.map((i) => <Link key={i.href} href={i.href} className="whitespace-nowrap border-b-2 border-transparent py-1 text-sm font-medium text-ink">{i.label}</Link>)}>
            <DesktopNav items={NAV} />
          </Suspense>
        </nav>
        <div className="ml-auto flex items-center gap-3 sm:gap-4">
          <ThemeToggle />
          {SITE.phone && (
            <a href={telHref(SITE.phone)} className="hidden whitespace-nowrap text-sm font-semibold text-ink xl:inline">
              {SITE.phone}
            </a>
          )}
          <Link href="/stock" className="hidden whitespace-nowrap text-sm font-medium text-sub underline-offset-4 hover:text-ink hover:underline sm:inline">Browse stock</Link>
          <Suspense fallback={<span className="hidden whitespace-nowrap text-sm font-medium text-sub sm:inline">Sign in</span>}>
            <AccountLink />
          </Suspense>
          <Link href="/request" className="inline-flex min-h-10 items-center whitespace-nowrap rounded-sm bg-accent px-4 text-sm font-semibold text-accent-ink transition-opacity hover:opacity-90">Get a quote</Link>
          <Suspense fallback={<span className="h-11 w-9 lg:hidden" />}>
            <MobileMenu items={MENU} />
          </Suspense>
        </div>
      </div>
    </header>
  );
}

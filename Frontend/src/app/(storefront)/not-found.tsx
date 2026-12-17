import Link from 'next/link';

/** Also what a buyer sees for a unit that has been sold or taken down. */
export default function NotFound() {
  return (
    <main className="mx-auto max-w-[1200px] px-4 py-20 sm:py-28">
      <h1 className="font-display text-[2.25rem] leading-[1.05] text-ink sm:text-[3rem]">This page isn’t here</h1>
      <p className="mt-4 max-w-prose text-[15px] leading-relaxed text-sub">If you were looking at a vehicle or machine, it has probably been sold. We may have something similar, or we can look for one.</p>
      <div className="mt-8 flex flex-wrap gap-3">
        <Link href="/stock" className="inline-flex min-h-11 items-center rounded-sm bg-accent px-5 text-sm font-semibold text-accent-ink hover:opacity-90">See what’s in stock</Link>
        <Link href="/request" className="inline-flex min-h-11 items-center rounded-sm border border-ink px-5 text-sm font-semibold text-ink hover:bg-surface">Ask us to find one</Link>
      </div>
    </main>
  );
}

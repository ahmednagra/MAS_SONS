import { Suspense } from 'react';
import Link from 'next/link';
import { redirect } from 'next/navigation';
import { AddNameForm, EditNameForm } from '@/components/admin/NameForms';
import { Card } from '@/components/ui';
import { isBuyingStaff } from '@/lib/buying';
import { getCurrentUser } from '@/lib/get-current-user';
import { TERM_KINDS, TERM_KIND_LABEL } from '@/lib/names';
import { getAccessToken } from '@/lib/session';
import { getStaffTermsServer } from '@/services/reference';

type Search = Promise<Record<string, string | string[] | undefined>>;

async function Names({ searchParams }: { searchParams: Search }) {
  const { kind: asked } = await searchParams;
  const kind = TERM_KINDS.find((k) => k === asked) ?? 'make';
  const token = await getAccessToken();
  if (!token) redirect('/login');
  if (!isBuyingStaff(await getCurrentUser())) return <p className="text-sm text-ink">Only admins and stock managers can change names. Ask one of them to add what you need.</p>;
  const terms = await getStaffTermsServer(kind, token);

  return (
    <>
      <nav aria-label="Kind of name" className="flex flex-wrap gap-2">
        {TERM_KINDS.map((k) => (
          <Link
            key={k} href={`/admin/names?kind=${k}`} aria-current={k === kind ? 'page' : undefined}
            className={`inline-flex min-h-11 items-center rounded-sm border px-4 text-sm font-semibold ${k === kind ? 'border-ink bg-ink text-paper' : 'border-line text-ink hover:border-ink'}`}
          >
            {TERM_KIND_LABEL[k]}
          </Link>
        ))}
      </nav>
      <Card key={kind}>
        <h2 className="mb-4 text-lg font-semibold text-ink">Add to {TERM_KIND_LABEL[kind].toLowerCase()}</h2>
        <AddNameForm kind={kind} />
      </Card>
      <section aria-labelledby="names-heading">
        <h2 id="names-heading" className="text-lg font-semibold text-ink">{TERM_KIND_LABEL[kind]}<span className="ml-2 text-sm font-normal text-sub">{terms.length}</span></h2>
        {terms.length === 0 ? <p className="mt-3 text-sm text-sub">None yet. Add the first one above.</p> : (
          <ul className="mt-3 border-t border-line">
            {terms.map((term) => (
              <li key={term.id} className="border-b border-line">
                <details className="group">
                  <summary className="flex min-h-12 cursor-pointer list-none flex-wrap items-center gap-x-4 gap-y-1 py-2 text-sm hover:bg-surface focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent [&::-webkit-details-marker]:hidden">
                    <span className="w-full font-semibold text-ink sm:w-48">{term.label_en}</span>
                    <span lang="ja" className="min-w-0 flex-1 break-words text-sub">{[term.label_ja, ...term.other_names].filter(Boolean).join('、')}</span>
                    {term.units > 0 && <span className="tabular-nums text-sub">{term.units} {term.units === 1 ? 'unit' : 'units'}</span>}
                    <span className="font-medium text-ink underline underline-offset-2 group-open:hidden">Edit</span>
                    <span className="hidden font-medium text-ink underline underline-offset-2 group-open:inline">Close</span>
                  </summary>
                  <EditNameForm term={term} />
                </details>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}

export const metadata = { title: 'Names — staff' };

export default function NamesPage({ searchParams }: { searchParams: Search }) {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Names</h1>
        <p className="mt-2 max-w-prose text-sm text-sub">
          Whatever a seller or colleague types, such as ユンボ or 四駆, is saved as the English name listed here. A name must be on
          the list before a unit that uses it can be published. Models only need to be in English letters.
        </p>
      </div>
      <Suspense fallback={<div className="h-64 animate-pulse rounded-sm bg-surface" />}>
        <Names searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

import { Suspense } from 'react';
import Link from 'next/link';
import { redirect } from 'next/navigation';
import { LedgerCorrectionForm } from '@/components/admin/LedgerCorrectionForm';
import { Button, FormField, Input } from '@/components/ui';
import { IDENTITY_LABEL, formatYen, isBuyingStaff } from '@/lib/buying';
import { getCurrentUser } from '@/lib/get-current-user';
import { toQueryString } from '@/lib/query-string';
import { getAccessToken } from '@/lib/session';
import { getLedgerServer } from '@/services/buying';
import type { LedgerEntry } from '@/types/buying';

type Search = Promise<Record<string, string | string[] | undefined>>;

const dateParam = (v: string | string[] | undefined) => (typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v) ? v : undefined);

function Entry({ entry }: { entry: LedgerEntry }) {
  const rows: Array<[string, React.ReactNode]> = [
    ['品目 · Item', `${entry.item_type} × ${entry.quantity}`],
    ['特徴 · Features', entry.features],
    ['代価 · Price', formatYen(entry.price_jpy)],
  ];
  if (entry.entry_type === 'purchase') {
    rows.push(
      ['氏名 · Name', entry.party_name],
      ['住所 · Address', entry.party_address],
      ['職業 · Occupation', entry.party_occupation],
      ['年齢 · Age', entry.party_age ?? '—'],
      ['確認方法 · Identity check', entry.identity_method && IDENTITY_LABEL[entry.identity_method]],
    );
  }
  return (
    <li className="rounded-sm border border-line bg-surface p-4">
      <h2 className="flex flex-wrap items-baseline gap-x-3 text-sm font-semibold text-ink">
        <span>No. {entry.id}</span>
        <span className="tabular-nums">{entry.transaction_date}</span>
        <span>{entry.entry_type === 'purchase' ? '受入 · Purchase' : '払出 · Sale'}</span>
      </h2>
      {entry.corrected_by_entry_id && <p className="mt-1 text-sm font-semibold text-accent">Corrected by entry {entry.corrected_by_entry_id}</p>}
      {entry.corrects_entry_id && <p className="mt-1 text-sm text-sub">Corrects entry {entry.corrects_entry_id}: {entry.correction_reason}</p>}
      <dl className="mt-3 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2 lg:grid-cols-4">
        {rows.map(([label, value]) => (
          <div key={label} className="min-w-0">
            <dt className="text-xs text-sub">{label}</dt>
            <dd className="break-words text-ink">{value}</dd>
          </div>
        ))}
      </dl>
      {!entry.corrected_by_entry_id && (
        <details className="mt-3 text-sm print:hidden">
          <summary className="w-fit cursor-pointer text-sub underline underline-offset-2 hover:text-ink">Correct a mistake</summary>
          <LedgerCorrectionForm entry={entry} />
        </details>
      )}
    </li>
  );
}

async function LedgerContent({ searchParams }: { searchParams: Search }) {
  const params = await searchParams;
  const [user, token] = await Promise.all([getCurrentUser(), getAccessToken()]);
  if (!token) redirect('/login?next=/admin/ledger');
  if (!isBuyingStaff(user)) return <p className="text-sm text-sub">Only buying staff can open the dealer ledger. Ask an admin if you need access.</p>;

  const range = { start: dateParam(params.start), end: dateParam(params.end) };
  const cursor = typeof params.cursor === 'string' && /^\d+$/.test(params.cursor) ? params.cursor : undefined;
  const { items, next_cursor } = await getLedgerServer({ ...range, cursor }, token);

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-4 print:hidden">
        <form className="flex flex-wrap items-end gap-3">
          <FormField label="From"><Input type="date" name="start" defaultValue={range.start} /></FormField>
          <FormField label="To"><Input type="date" name="end" defaultValue={range.end} /></FormField>
          <Button variant="secondary">Show dates</Button>
        </form>
        <a href={`/api/v0/admin/ledger/export${toQueryString(range)}`} download className="text-sm font-semibold text-accent hover:underline">
          Download as CSV
        </a>
      </div>
      {items.length === 0 ? (
        <p className="text-sm text-sub">
          {range.start || range.end ? 'No entries between these dates.' : 'No entries yet. One is added each time a unit is marked as purchased or sold.'}
        </p>
      ) : (
        <ol className="flex flex-col gap-3">{items.map((e) => <Entry key={e.id} entry={e} />)}</ol>
      )}
      {next_cursor != null && (
        <Link href={`/admin/ledger${toQueryString({ ...range, cursor: next_cursor })}`} className="self-center text-sm font-semibold text-ink hover:underline">
          Older entries →
        </Link>
      )}
    </>
  );
}

export const metadata = { title: 'Dealer ledger — staff' };

export default function LedgerPage({ searchParams }: { searchParams: Search }) {
  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold tracking-tight text-ink">Dealer ledger <span lang="ja" className="text-sub">古物台帳</span></h1>
      <Suspense fallback={<div role="status" aria-label="Loading ledger" className="h-64 animate-pulse rounded-sm bg-surface" />}>
        <LedgerContent searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

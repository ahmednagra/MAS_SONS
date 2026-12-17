'use client';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { useAdminStockList } from '@/hooks/queries';
import { formatUsd } from '@/lib/format';
import { toQueryString } from '@/lib/query-string';
import { UNIT_STATUSES, UNIT_STATUS_LABEL, isPublicStatus, isUnitStatus } from '@/lib/unit-status';
import { Button, FormField, Select, Table, TableHead, TableHeaderCell, TableRow, TableCell } from '@/components/ui';

const PAGE_SIZE = 20;

export function StockTable() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const cursor = Number(searchParams.get('cursor')) || undefined;
  const statusParam = searchParams.get('status');
  const status = isUnitStatus(statusParam) ? statusParam : undefined;
  const { data, isPending, isError, refetch } = useAdminStockList({ cursor, status, limit: PAGE_SIZE });

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Stock</h1>
        <FormField label="Status">
          <Select value={status ?? ''} onChange={(e) => router.push(`/admin/stock${toQueryString({ status: e.target.value })}`)}>
            <option value="">All</option>
            {UNIT_STATUSES.map((s) => <option key={s} value={s}>{UNIT_STATUS_LABEL[s]}</option>)}
          </Select>
        </FormField>
      </div>

      {isPending ? (
        <p role="status" className="text-sub">Loading stock…</p>
      ) : isError ? (
        <div role="alert" className="flex flex-wrap items-center gap-3 text-sm text-ink">
          <p>Stock couldn’t be loaded.</p>
          <Button variant="secondary" onClick={() => refetch()}>Try again</Button>
        </div>
      ) : data.items.length === 0 ? (
        <p role="status" className="text-sm text-sub">
          {status ? `No units with the status “${UNIT_STATUS_LABEL[status]}”.` : 'No units yet.'}
        </p>
      ) : (
        <Table>
          <TableHead>
            <TableHeaderCell>Unit</TableHeaderCell>
            <TableHeaderCell>Price</TableHeaderCell>
            <TableHeaderCell>Status</TableHeaderCell>
            <TableHeaderCell className="hidden sm:table-cell">Website</TableHeaderCell>
          </TableHead>
          <tbody>
            {data.items.map((unit) => (
              <TableRow key={unit.id}>
                <TableCell className="min-w-36">
                  <Link href={`/admin/stock/${unit.slug}`} className="font-medium text-ink hover:text-accent">
                    {[unit.year, unit.make, unit.model].filter(Boolean).join(' ')}
                  </Link>
                </TableCell>
                <TableCell className="tabular-nums">{unit.price_usd == null ? '—' : formatUsd(unit.price_usd)}</TableCell>
                <TableCell>{UNIT_STATUS_LABEL[unit.status]}</TableCell>
                <TableCell className="hidden text-sub sm:table-cell">{isPublicStatus(unit.status) ? 'Visible' : 'Hidden'}</TableCell>
              </TableRow>
            ))}
          </tbody>
        </Table>
      )}

      {data?.next_cursor != null && (
        <nav aria-label="Pages" className="flex justify-center">
          <Button variant="secondary" onClick={() => router.push(`/admin/stock${toQueryString({ status, cursor: data.next_cursor })}`)}>
            Next →
          </Button>
        </nav>
      )}
    </div>
  );
}

import { NextRequest, NextResponse } from 'next/server';
import { extractBearerToken } from '@/lib/auth-utils';
import { logger } from '@/lib/logger';
import { exportLedgerServer } from '@/services/buying';

export async function GET(request: NextRequest) {
  const authToken = extractBearerToken(request);
  if (!authToken) return NextResponse.json({ error: 'Unauthorized', error_code: 'UNAUTHORIZED' }, { status: 401 });

  const params = request.nextUrl.searchParams;
  try {
    const res = await exportLedgerServer({ start: params.get('start') ?? undefined, end: params.get('end') ?? undefined }, authToken);
    if (!res.ok) return NextResponse.json({ error: 'The ledger could not be exported', error_code: 'REQUEST_FAILED' }, { status: res.status });
    return new NextResponse(res.body, {
      headers: {
        'Content-Type': 'text/csv; charset=utf-8',
        'Content-Disposition': 'attachment; filename="kobutsu-ledger.csv"',
        'Cache-Control': 'no-store',
      },
    });
  } catch (error) {
    logger.error('GET /api/v0/admin/ledger/export failed', error instanceof Error ? error.message : 'Unknown error');
    return NextResponse.json({ error: 'The ledger could not be exported', error_code: 'INTERNAL_ERROR' }, { status: 500 });
  }
}

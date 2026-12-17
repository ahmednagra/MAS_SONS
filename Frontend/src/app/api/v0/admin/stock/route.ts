import { NextRequest, NextResponse } from 'next/server';
import { ApiError } from '@/lib/api-result';
import { extractBearerToken } from '@/lib/auth-utils';
import { logger } from '@/lib/logger';
import { searchAdminStockServer } from '@/services/stock/stock.server';

export async function GET(request: NextRequest) {
  const authToken = extractBearerToken(request);
  if (!authToken) return NextResponse.json({ error: 'Unauthorized', error_code: 'UNAUTHORIZED' }, { status: 401 });

  try {
    const result = await searchAdminStockServer(Object.fromEntries(request.nextUrl.searchParams), authToken);
    return NextResponse.json(result, { status: 200 });
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Unknown error';
    // Keep 401/403 as they are: the caller needs to tell "sign in again" from "something broke".
    const status = error instanceof ApiError && error.status >= 400 ? error.status : 500;
    logger.error('GET /api/v0/admin/stock failed', message);
    return NextResponse.json({ error: message, error_code: status === 500 ? 'INTERNAL_ERROR' : 'REQUEST_FAILED' }, { status });
  }
}

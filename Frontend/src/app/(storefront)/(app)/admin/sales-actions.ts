'use server';
import { updateTag } from 'next/cache';
import { redirect } from 'next/navigation';
import { z } from 'zod';
import { runAdminAction, type SaveResult } from '@/lib/admin-action';
import { PAYMENT_STEPS, SHIPPING_STEPS, SOURCING_STATUSES } from '@/lib/sales';
import {
  cancelOrderServer, createOrderServer, offerUnitServer, sendQuoteServer, setPaymentServer, setQuoteClosedServer, setShippingServer, setSourcingStatusServer,
} from '@/services/sales';
import type { FormChanges } from '@/types/buying';
import type { StaffOrder } from '@/types/orders';
import type { SendQuoteInput } from '@/types/quote-requests';
import type { SourcingStatus } from '@/types/sourcing-requests';

const Id = z.number().int().positive();
const Money = z.number().min(0).max(10_000_000);
const Reason = z.string().trim().min(1).max(500);
const INVALID: SaveResult = { error: 'That didn’t work. Reload the page and try again.' };

const Quote = z.object({
  items: z.object({ unit: Money.positive(), freight: Money, insurance: Money, inspection: Money, documents: Money, other: Money }).partial(),
  message: z.string().trim().max(2000).nullable(),
  valid_days: z.number().int().min(1).max(60),
  previous_quoted_at: z.string().max(40).nullable(),
});

export async function sendQuote(id: number, input: SendQuoteInput): Promise<SaveResult> {
  const parsed = Quote.safeParse(input);
  if (!Id.safeParse(id).success || !parsed.success) return { error: 'Check the amounts: use numbers of 0 or more, and enter a unit price.' };
  return runAdminAction(async (token) => void (await sendQuoteServer(id, parsed.data, token)));
}

export async function closeQuote(id: number, reason: string): Promise<SaveResult> {
  const parsed = Reason.safeParse(reason);
  if (!parsed.success) return { error: 'Say why you’re closing it.' };
  return runAdminAction(async (token) => void (await setQuoteClosedServer(Id.parse(id), { closed: true, reason: parsed.data }, token)));
}

export async function reopenQuote(id: number): Promise<SaveResult> {
  return runAdminAction(async (token) => void (await setQuoteClosedServer(Id.parse(id), { closed: false }, token)));
}

export async function setSourcingStatus(id: number, status: SourcingStatus): Promise<SaveResult> {
  if (!z.enum(SOURCING_STATUSES).safeParse(status).success) return INVALID;
  return runAdminAction(async (token) => void (await setSourcingStatusServer(Id.parse(id), status, token)));
}

const Offer = z.object({
  unit_ref: z.string().trim().min(1).max(300),
  destination_country: z.string().length(2).optional(),
  incoterm: z.enum(['FOB', 'CFR', 'CIF']).optional(),
});

/** Opens the new quote, where the price is filled in and sent. */
export async function offerUnit(id: number, input: FormChanges): Promise<SaveResult> {
  const parsed = Offer.safeParse(Object.fromEntries(Object.entries(input).filter(([, v]) => v)));
  if (!parsed.success) return { error: 'Enter the unit’s reference.' };
  let quoteId: number | undefined;
  const result = await runAdminAction(async (token) => { quoteId = (await offerUnitServer(Id.parse(id), parsed.data, token)).id; });
  if (quoteId) redirect(`/admin/quotes/${quoteId}`);
  return result;
}

export async function createOrder(quoteId: number, price: number): Promise<SaveResult> {
  if (!Money.positive().safeParse(price).success) return { error: 'Enter the agreed price.' };
  let orderId: number | undefined;
  const result = await runAdminAction(async (token) => {
    orderId = (await createOrderServer({ quote_request_id: Id.parse(quoteId), final_price_usd: price }, token)).id;
  });
  if (orderId) redirect(`/admin/orders/${orderId}`);
  return result;
}

/** A payment or a cancellation can reserve or release the unit, which the public pages show. */
async function changeOrder(run: (token: string) => Promise<StaffOrder>): Promise<SaveResult> {
  return runAdminAction(async (token) => {
    const order = await run(token);
    updateTag(`unit:${order.unit_slug}`);
    updateTag('stock');
  });
}

const Payment = z.object({ payment_status: z.enum(PAYMENT_STEPS), expected_status: z.enum(PAYMENT_STEPS), invoice_number: z.string().trim().min(1).max(50).optional() });

export async function setPayment(id: number, input: z.infer<typeof Payment>): Promise<SaveResult> {
  const parsed = Payment.safeParse(input);
  return parsed.success ? changeOrder((token) => setPaymentServer(Id.parse(id), parsed.data, token)) : INVALID;
}

const Shipping = z.object({ shipping_status: z.enum(SHIPPING_STEPS), expected_status: z.enum(SHIPPING_STEPS) });

export async function setShipping(id: number, input: z.infer<typeof Shipping>): Promise<SaveResult> {
  const parsed = Shipping.safeParse(input);
  return parsed.success ? changeOrder((token) => setShippingServer(Id.parse(id), parsed.data, token)) : INVALID;
}

export async function cancelOrder(id: number, reason: string): Promise<SaveResult> {
  const parsed = Reason.safeParse(reason);
  return parsed.success ? changeOrder((token) => cancelOrderServer(Id.parse(id), parsed.data, token)) : { error: 'Say why it’s being cancelled.' };
}


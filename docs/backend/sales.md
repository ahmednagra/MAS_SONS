# Quotes, sourcing and orders

How a buyer's question becomes a sale. Staff screens: `/admin/quotes`, `/admin/sourcing`, `/admin/orders`. Any staff member may
use them. Code: `QuoteRequestService`, `SourcingRequestService`, `OrderService`.

## The steps

1. **Quote request.** From a unit's page or a stock card. Staff get an alert that links to it.
2. **Quote.** Itemised: unit, freight, insurance, inspection, documents, other. The server adds it up. FOB can't contain
   freight or insurance, C&F must have freight, CIF needs both. Valid 7 days unless staff choose longer (Terms of Sale).
3. **Order.** Made from the quote at the agreed price. Nothing is reserved yet.
4. **Invoice sent.** Needs an invoice number, used once. Staff make and send the invoice themselves.
5. **Deposit received.** This reserves the unit, because the Terms say the deposit does. The buyer is emailed.
6. **Paid in full.** The buyer is emailed. Staff then mark the unit as sold on its own page, which writes the dealer ledger.
7. **Shipping.** Booked to delivered. Can't start before the deposit. Each new step is emailed once.

**Sourcing requests** are answered with one of our units: staff give its reference, which starts a normal quote.

## Rules that protect the sale

- **A unit can't be sold twice.** Several buyers may hold quotes or unpaid orders for one unit, but only one order can have a
  deposit. The unique index `uq_orders_unit_paid` enforces it; the services explain it.
- **Two colleagues can't overwrite each other.** A quote names the answer it replaces, and status changes name the status on
  screen. If either is out of date, the API answers 409.
- **Cancelling** is final, needs a reason, and is possible until the unit is loaded. It puts a reserved unit back on sale and
  reopens the quote. The buyer isn't emailed and money isn't returned: staff do both.
- **Alerts never break saving.** `quietly()` logs a failed notification and keeps the saved work.
- **Limits:** 15 requests a day per email address and 120 an hour in total, because each one sends an email.

## Email

Nothing is sent until `EMAIL_PROVIDER=smtp` and the `SMTP_*` settings are filled in; before that, emails go to the log.

- `EMAIL_REPLY_TO` is the inbox staff read. Without it, quotes ask buyers to write through the website instead of replying.
- `SITE_URL` is needed for links in emails. Signing in by email is refused without it.
- Templates are in `app/Templates/emails`. `tests/orders` renders each sales email, so a missing value fails a test.

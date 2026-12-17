import { INCOTERM_LABEL, QUOTE_ITEMS, QUOTE_ITEM_LABEL, formatMoney } from '@/lib/sales';
import type { QuoteRequest } from '@/types/quote-requests';

/** The quotation as the buyer receives it. */
export function QuoteBreakdown({ quote }: { quote: QuoteRequest }) {
  if (quote.quoted_price_usd == null) return null;
  const items = quote.quote_items;
  return (
    <table className="w-full max-w-md text-sm">
      <tbody>
        {items && QUOTE_ITEMS.filter((k) => items[k] > 0).map((k) => (
          <tr key={k} className="border-b border-line">
            <th scope="row" className="py-2 pr-4 text-left font-normal text-sub">{QUOTE_ITEM_LABEL[k]}</th>
            <td className="py-2 text-right tabular-nums text-ink">{formatMoney(items[k])}</td>
          </tr>
        ))}
        <tr>
          <th scope="row" className="py-2.5 pr-4 text-left font-semibold text-ink">Total ({INCOTERM_LABEL[quote.incoterm]})</th>
          <td className="py-2.5 text-right text-lg font-semibold tabular-nums text-ink">{formatMoney(quote.quoted_price_usd)}</td>
        </tr>
      </tbody>
    </table>
  );
}

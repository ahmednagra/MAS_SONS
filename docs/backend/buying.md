# Buying records and the dealer ledger

Staff only. None of this may appear in a buyer-facing response, a public page or a cached function.

| Table | Holds |
|---|---|
| `parties` | People and companies we trade with. Seller is a role, so the same record can later be a buyer |
| `unit_trades` | One row per unit: seller, asking price, our offer, purchase price, sale price. Yen, tax included |
| `unit_costs` | Haulage, repair, fees and so on. Removed lines are soft-deleted |
| `ledger_entries` | The dealer ledger (古物台帳) |

Profit = sale price − (purchase price + costs). It is worked out when read, never stored.

## Enquiries from /sell

Each enquiry on the Japanese page saves three things together: the seller's own words and photos (`buyback_leads`), an
`offered` unit, and a new seller. Staff find it under **Offers** (`/admin/stock?status=offered`).

- **Photos** travel with the form as files. The page shrinks them first, which also removes the location data phones add.
  They stay with the enquiry and never join the unit's public gallery.
- **Sending twice saves once**, through a `submission_id` made by the form.
- **Limits** (in `BuybackLeadService`): 6 photos, 5 enquiries a day per phone number, 60 an hour in total. They count rows in
  the table, so they work without Redis.
- **A web enquiry is never joined to an existing seller**, because anyone can type someone else's name and number.
- **Staff alerts name the unit, not the seller**, because they go to all staff.
- **Contact buttons** read `NEXT_PUBLIC_CONTACT_PHONE` and `NEXT_PUBLIC_LINE_ID`. Until they are set, the page shows 準備中
  ("coming soon") and points to the form. Never show masked or made-up digits: people try to call them.

## Who can do what

| | Admin, stock manager | Sales |
|---|---|---|
| Add a unit at first contact, edit listing details, publish, reserve, sell | Yes | Yes |
| See sellers, yen prices, costs, the ledger | Yes | No |
| Mark as valued, declined or purchased | Yes | No |

`require_buying_staff` in `app/Utils/Helpers.py` enforces this. A test fails if a route is added to
`routes/api/v0/admin/buying.py` without it.

## What each step needs

| Move to | Needs |
|---|---|
| valued | Our offer |
| declined | A note saying why |
| purchased | Everything the ledger needs (below). Writes the purchase entry, then locks those fields |
| available | Body type, year, price, port, grade, chassis or serial number, description, repair history, and names from the [list](bilingual-names.md) |
| sold | Nothing extra. Writes the sale entry |

## The ledger

Required by the Secondhand Articles Dealer Act (古物営業法).

- **Purchase (Art. 16):** date, item, quantity, features, the seller's name, address, occupation and age, and how identity
  was checked (Art. 15). We also record the price, which the consumption tax rules need.
- **Sale:** date, item, quantity and features. The buyer's details are not required for cars (Enforcement Regulation
  Art. 18-2), and machinery sales need no entry at all (Art. 18-1). We record both the same way.
- **Retention:** 3 years under the Act (Art. 18). Tax records need 7, so never delete entries.
- **No edits:** a database trigger rejects UPDATE, DELETE and TRUNCATE. A mistake is fixed by adding a correcting entry,
  and the original stays visible.
- An entry is a copy of the facts on the day. Later changes to the seller or the unit don't alter it.
- It must be viewable on the spot if the police ask: `/admin/ledger`, or the CSV download.

Never store a My Number (個人番号). Record only that the card was shown.

Audit logs name the buying fields that changed, never their values.

## To confirm with a 行政書士 or the police licensing desk

- Whether large machinery with a number plate counts as 自動車 rather than 機械工具類.
- What to record when the seller is a company. We record the company and the contact person, with no age.
- The privacy notice on `/sell` (`SITE_JA.privacy` in `Frontend/src/config/site.ts`) and how long to keep the details of
  sellers we declined. The notice says what the system does; nobody qualified has reviewed it.

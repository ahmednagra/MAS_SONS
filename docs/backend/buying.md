# Buying records and the dealer ledger

Staff only. None of this may appear in a buyer-facing response, a public page or a cached function.

| Table | Holds |
|---|---|
| `parties` | People and companies we trade with. Seller is a role, so the same record can later be a buyer |
| `unit_trades` | One row per unit: seller, asking price, our offer, purchase price, sale price. Yen, tax included |
| `unit_costs` | Haulage, repair, fees and so on. Removed lines are soft-deleted |
| `ledger_entries` | The dealer ledger (古物台帳) |

Profit = sale price − (purchase price + costs). It is worked out when read, never stored.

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
| available | Body type, year, price, port, grade, chassis or serial number, description |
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
- The privacy notice and how long to keep the details of sellers we declined.

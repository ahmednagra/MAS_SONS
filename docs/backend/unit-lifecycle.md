# Unit lifecycle

One record follows a vehicle or machine from first seller contact to sale ([ADR 0001](../decisions/0001-lifecycle-and-scope.md), Decision 1).
The rules live in `Backend/app/Utils/Enums.py`.

| Status | Meaning | Buyers see it | Can move to |
|---|---|---|---|
| offered | A seller has contacted us | No | valued, declined |
| valued | We have given them a price | No | purchased, declined |
| declined | We passed, or they refused | No | final |
| purchased | Bought, not yet collected | No | draft, archived |
| draft | In the yard, being prepared. New units start here | No | available, archived |
| available | On the website | **Yes** | reserved, sold, unavailable |
| reserved | On the website, held for a buyer | **Yes** | sold, available, unavailable |
| sold | Sold | No | final |
| unavailable | Withdrawn for now | No | available, draft, archived |
| archived | Closed, kept for the record | No | final |

A buyer's deposit moves a unit from available to reserved, and cancelling that order moves it back ([sales](sales.md)).
Don't add a status without an ADR. Some moves need details filled in first; see [buying records](buying.md).

## Preparing a unit for buyers

The staff page lists what is still missing (`missing_to_publish`, from `UnitDetailsService`).

- **Repair history (修復歴) is empty until staff answer it.** Never give it a default: the website would then advertise "No
  repair history" for a unit nobody checked.
- **Make, type, fuel, drivetrain and port must be on the [list of names](bilingual-names.md)**, and the model in English
  letters. A unit whose Japanese name couldn't be translated has an address like `/stock/unit-3fa9c1d2`; it gets a readable
  one when its name is changed.
- **Photos** are advised, not required. The first one is the main photo. Staff pages shrink them before sending, which
  removes location data. Removing one only hides it, so it can be undone.
- **Features** (air conditioning, hydraulic breaker and so on) are advised. Vehicles and equipment have their own lists, in
  the `features` table with a Japanese name each. Add new ones in a migration, as 0007 does. Staff send only the boxes they
  changed. Un-ticking keeps the row, so the sample data doesn't put the feature back at the next start. The website hides
  the section until at least one is ticked.
- **The inspection sheet** is public. Replacing or deleting it deletes the file, in case it shows personal details.

## Rules for code

- **Buyer-facing queries on `units` must include `StockService._public()`.** Use `StockService.require_public()` before
  accepting a unit id from a buyer. A hidden unit answers 404, the same as one that doesn't exist.
- Staff read through `/admin/stock`, never the public endpoints.
- Change a status only through `UnitStatusService.change()`. It locks the row, checks the move, rejects a change made from an
  out-of-date page (409) and writes `unit_status_history`, which is kept permanently.
- A cached page that lists units needs `cacheTag('stock')`, or a hidden unit stays on it until the cache expires.

`tests/stock/test_lifecycle.py` checks every status against every buyer path. Add new buyer paths there.

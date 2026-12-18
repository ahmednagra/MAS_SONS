# Documentation

Everything written about the project lives here. Nothing under `Frontend/` or `Backend/`.

When two documents disagree, the higher one in this list wins:

1. **The database and the code** — what actually runs. Migrations in `Backend/alembic/versions/`.
2. **`decisions/`** — architecture decision records (ADRs): what was decided and why.
3. **Guides and specs** (this folder, `backend/`) — how to build things here.
4. **`planning/`** — the original 2026 vision and plans. Background reading, not instructions.

A change of direction gets a new ADR that names the one it replaces. Don't edit an accepted ADR's decision.

## Decisions

| ADR | Decides | Built so far |
|---|---|---|
| [0001](decisions/0001-lifecycle-and-scope.md) | One inventory record from first seller contact, bilingual reference data, buying side first | Vehicles and equipment share one table, with the full [status lifecycle](backend/unit-lifecycle.md) and [buying records](backend/buying.md). The `/sell` form feeds it. [Bilingual names](backend/bilingual-names.md) are in place |
| [0002](decisions/0002-commerce-capabilities.md) | Export, payments, referral commission, attribution, search aliases | FOB/CFR/CIF terms and search aliases. The rest is not built |

## Guides and specs

- [Feature audit](Car%20Marketplace%20Feature%20Audit%20%20Module%20Details.md) — the product spec both sides build against
- [API flow](API%20Flow%20Structure%20Guide%20for%20NextJS%20+%20FastAPI.md) — the contract between Frontend and Backend
- [Rendering and SEO](RENDERING_AND_SEO_GUIDE.md) and [React Query](REACT_QUERY_GUIDE.md) — Frontend
- [Unit lifecycle](backend/unit-lifecycle.md) — statuses, who sees what, allowed moves
- [Buying records and the dealer ledger](backend/buying.md) — sellers, yen prices, costs, legal requirements
- [Quotes, sourcing and orders](backend/sales.md) — from a buyer's question to delivery, and the email settings
- [Bilingual names](backend/bilingual-names.md) — makes, types, fuels and ports in English and Japanese
- [Database migrations](backend/migrations.md) — how to change the schema
- [Database schema](backend/databaseschema.md), [directory structure](backend/directorystructure.md), [coding conventions](backend/codingconventions.md) — Backend
- [Shared infrastructure](backend/sharedinfrastructure.md), [email](backend/emailsubsystem.md), [notifications](backend/notificationssubsystem.md), [WebSocket](backend/websocketsubsystem.md) — Backend subsystems
- [Deployment](deployment.md) — the server, DNS, deploying, logins, and keeping StepNow unaffected

`backend/data for seeders/` holds the raw listings the demo catalog was made from.

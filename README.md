# M.A.S & SONS — Monorepo

Japan-based exporter of used vehicles and heavy equipment. Single-company, single stock pool, FOB/CFR/CIF quotes to international buyers.

```
Frontend/   Next.js 16 · React 19 · TypeScript · Tailwind v4 · TanStack Query v5
Backend/    FastAPI · SQLAlchemy 2 · Alembic · PostgreSQL · Redis (optional locally)
docs/       All documentation — start at docs/README.md
deploy/     Server config for the client preview
scripts/    deploy.sh
```

## Getting started

You need Python 3.11+, Node 20.9+ and PostgreSQL 16+.

Backend, on port 8000. Run it from `Backend/`, or it won't find its `.env`:

```bash
cd Backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env                        # then set the DB_* values and SECRET_KEY
.venv/bin/python -m scripts.migrate_db      # create or update the schema
.venv/bin/python -m scripts.seed_db         # demo catalog
.venv/bin/python -m uvicorn main:app --port 8000
```

Frontend, on port 3000, in a second terminal:

```bash
cd Frontend
cp .env.example .env.local                  # API_BASE_URL=http://127.0.0.1:8000
npm install && npm run dev
```

## Docs

[docs/README.md](docs/README.md) is the index and says which document wins when two disagree. To change the
database, read [docs/backend/migrations.md](docs/backend/migrations.md) first.

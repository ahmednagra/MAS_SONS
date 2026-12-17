# Database migrations

The schema is owned by Alembic. Changing a model does nothing to a database until a migration says so.

Run everything from `Backend/`.

## Apply

```bash
.venv/bin/python -m scripts.migrate_db
```

Safe to run any number of times. It takes a lock so two runs can't overlap, applies pending migrations,
and creates this month's and next month's log partitions. `scripts/deploy.sh` runs it before the backend
starts, and `mas-maintenance.timer` runs it daily.

The app does not change the schema when it boots. It refuses to start if a migration is pending. A database
that is *newer* than the code only logs a warning, so rolling back to an older release still works.

## Change the schema

1. Edit the model in `app/Models/`.
2. Generate: `.venv/bin/alembic revision --autogenerate -m "add purchase price to units"`
3. **Read the generated file.** Autogenerate misses CHECK constraint changes and sees a rename as drop + add.
4. Apply it, then run `.venv/bin/alembic check`. It should report no new operations.

Keep each migration compatible with the release already running: add the new column, backfill it, switch the
code, and drop the old column in a later release. Never edit a migration that has been deployed.

## Databases created before Alembic

Earlier versions built tables with `create_all` and recorded no version. The first `migrate_db` run compares
such a database with the baseline migration. If they match, it records the baseline and carries on. If they
differ, it changes nothing and lists the differences.

For a local database with nothing worth keeping, the fix is to drop it and run `migrate_db` and `seed_db` again.

## Log partitions

`notifications`, `email_logs`, `audit_logs` and `websocket_connection_log` are split by month. Migrations own
the parent tables. `app/Utils/partitioning.py` owns the monthly partitions, and Alembic ignores them.

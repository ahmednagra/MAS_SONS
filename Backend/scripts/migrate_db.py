# scripts/migrate_db.py
# Schema step of scripts/deploy.sh: applies pending Alembic migrations, then creates the current + next
# monthly partition of every partitioned table. Idempotent, and run before the service starts so a bad
# migration never reaches a running backend. Also run daily by mas-maintenance.timer so a long-running
# backend never reaches a month that has no partition (inserts into notifications/email_logs/audit_logs
# would fail). See docs/backend/migrations.md.
#
#   cd Backend && ./.venv/bin/python -m scripts.migrate_db
import sys

from config.database import engine
from app.Utils.Logger import logger
from app.Utils.migrations import SchemaError, run_migrations
from app.Utils.partitioning import ensure_all_partitions


def main() -> int:
    try:
        revision = run_migrations()
    except SchemaError as e:
        logger.error(f"[migrate] {e}")
        return 1
    ensure_all_partitions(engine)
    logger.info(f"[migrate] schema at revision {revision}, partitions current + next month")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# app/Utils/migrations.py
# Applies Alembic migrations, adopts databases built before Alembic, and checks the schema at startup
# (docs/backend/migrations.md).
import re
from pathlib import Path
from typing import Optional

from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.pool import NullPool

from app.Utils.Logger import logger
from app.Utils.partitioning import PARTITIONED_TABLES
from config.settings import settings

BACKEND_ROOT = Path(__file__).resolve().parents[2]
BASELINE_REVISION = "0001"
_LOCK_KEY = 7_230_401  # arbitrary, but must never change: it is what stops two migration runs overlapping
_CHECK_SCHEMA = "_baseline_check"
_PARTITION_RE = re.compile(rf"^({'|'.join(PARTITIONED_TABLES)})_\d{{4}}_\d{{2}}$")


class SchemaError(RuntimeError):
    """The database schema is not in a state this code can use."""


def include_name(name: Optional[str], type_: str, parent_names: dict) -> bool:
    """Hide monthly partitions from autogenerate; app/Utils/partitioning.py owns them."""
    return not (type_ == "table" and name and _PARTITION_RE.match(name))


def create_migration_engine() -> Engine:
    """Separate from the app's pool: no statement timeout, but give up quickly if a table is locked
    instead of queueing every other query behind the migration."""
    return create_engine(settings.DATABASE_URL, poolclass=NullPool, connect_args={"options": "-c lock_timeout=10s"})


def alembic_config() -> Config:
    return Config(str(BACKEND_ROOT / "alembic.ini"))


def _script() -> ScriptDirectory:
    return ScriptDirectory.from_config(alembic_config())


def _current_revision(conn: Connection) -> Optional[str]:
    return MigrationContext.configure(conn).get_current_revision()


def _describe_schema(conn: Connection, schema: str) -> set[str]:
    """Every column, constraint, index and partition key in `schema`, one comparable line each."""
    conn.execute(text(f'SET LOCAL search_path TO "{schema}", public'))
    rows = conn.execute(
        text(
            """
            WITH t AS (
                SELECT c.oid, c.relname, c.relkind FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = :schema AND c.relkind IN ('r', 'p') AND NOT c.relispartition
                  AND c.relname <> 'alembic_version'
            )
            SELECT 'column ' || t.relname || '.' || a.attname || ' ' || format_type(a.atttypid, a.atttypmod)
                   || CASE WHEN a.attnotnull THEN ' NOT NULL' ELSE '' END
                   || CASE WHEN a.attgenerated <> '' THEN ' GENERATED ' ELSE ' DEFAULT ' END
                   || coalesce(pg_get_expr(d.adbin, d.adrelid), 'none')
              FROM t JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum > 0 AND NOT a.attisdropped
              LEFT JOIN pg_attrdef d ON d.adrelid = t.oid AND d.adnum = a.attnum
            UNION ALL
            SELECT 'constraint ' || t.relname || '.' || k.conname || ' ' || pg_get_constraintdef(k.oid)
              FROM t JOIN pg_constraint k ON k.conrelid = t.oid WHERE k.contype <> 'n'
            UNION ALL
            SELECT 'index ' || pg_get_indexdef(i.indexrelid) FROM t JOIN pg_index i ON i.indrelid = t.oid
            UNION ALL
            SELECT 'partitioned ' || t.relname || ' ' || pg_get_partkeydef(t.oid) FROM t WHERE t.relkind = 'p'
            """
        ),
        {"schema": schema},
    ).scalars()
    return {row.replace(f'"{schema}".', "").replace(f"{schema}.", "") for row in rows}


def _baseline_differences(conn: Connection) -> list[str]:
    """Build the baseline in a scratch schema, compare it with the live tables, and roll it all back."""
    baseline = _script().get_revision(BASELINE_REVISION).module
    with conn.begin() as tx:
        actual = _describe_schema(conn, "public")
        conn.execute(text(f'CREATE SCHEMA "{_CHECK_SCHEMA}"'))
        conn.execute(text(f'SET LOCAL search_path TO "{_CHECK_SCHEMA}", public'))
        with Operations.context(MigrationContext.configure(conn)):
            baseline.upgrade()
        expected = _describe_schema(conn, _CHECK_SCHEMA)
        tx.rollback()
    return [f"missing:    {x}" for x in sorted(expected - actual)] + [f"unexpected: {x}" for x in sorted(actual - expected)]


def _adopt_if_unversioned(conn: Connection) -> None:
    """Record the baseline on a database that create_all built before Alembic, but only if it matches."""
    with conn.begin():
        if _current_revision(conn) is not None:
            return
        if conn.execute(text("SELECT to_regclass('public.units')")).scalar() is None:
            return  # empty database: the baseline creates everything
    differences = _baseline_differences(conn)
    if differences:
        raise SchemaError(
            "This database has tables but no migration history, and it does not match the baseline migration. "
            "Nothing was changed. See docs/backend/migrations.md. Differences:\n  " + "\n  ".join(differences)
        )
    with conn.begin():
        MigrationContext.configure(conn).stamp(_script(), BASELINE_REVISION)
    logger.info(f"[migrate] existing database matches the baseline; recorded revision {BASELINE_REVISION}")


def run_migrations() -> str:
    """Bring the database to the newest revision and return it. Concurrent callers wait their turn."""
    engine = create_migration_engine()
    with engine.connect() as conn:
        with conn.begin():
            # Waiting for another run to finish is expected, so the lock itself is exempt from lock_timeout.
            conn.execute(text("SET LOCAL lock_timeout = '5min'"))
            conn.execute(text("SELECT pg_advisory_lock(:key)"), {"key": _LOCK_KEY})
        # Closing the connection releases the lock, including when a migration fails.
        _adopt_if_unversioned(conn)
        config = alembic_config()
        config.attributes["connection"] = conn
        with conn.begin():
            command.upgrade(config, "head")
        with conn.begin():
            return _current_revision(conn) or ""


def assert_schema_current(engine: Engine) -> None:
    """Startup guard: fail if a migration is pending, tolerate a database newer than this code (a rollback)."""
    script = _script()
    head = script.get_current_head()
    with engine.connect() as conn:
        current = _current_revision(conn)
    if current == head:
        return
    if current is not None and current not in {r.revision for r in script.walk_revisions()}:
        logger.warning(f"Database revision {current} is newer than this release ({head}); continuing")
        return
    raise SchemaError(
        f"Database is at revision {current or 'none'}, this release needs {head}. "
        "Run `python -m scripts.migrate_db` from Backend/ first."
    )

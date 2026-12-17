# alembic/env.py
# Alembic entrypoint. app/Utils/migrations.py passes in its own locked connection; the `alembic` CLI
# (revision --autogenerate, check, history) opens one here.
from alembic import context

from app.Models import Base
from app.Utils.migrations import create_migration_engine, include_name


def run(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        include_name=include_name,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Offline (--sql) mode is not supported; run against a database.")

provided = context.config.attributes.get("connection")
if provided is not None:
    run(provided)
else:
    with create_migration_engine().connect() as conn:
        run(conn)

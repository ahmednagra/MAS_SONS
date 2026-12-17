# tests/migrations/test_migrations.py
# Migration rules that need no database. Applying them is checked by scripts/migrate_db.py itself.
import pytest

from app.Utils import migrations
from app.Utils.partitioning import PARTITIONED_TABLES


def test_history_is_one_line_from_the_baseline():
    script = migrations._script()
    assert len(script.get_heads()) == 1  # two heads means two branches each added a migration
    assert [r.revision for r in script.walk_revisions()][-1] == migrations.BASELINE_REVISION


@pytest.mark.parametrize("table", PARTITIONED_TABLES)
def test_autogenerate_ignores_monthly_partitions_only(table):
    assert not migrations.include_name(f"{table}_2026_12", "table", {})
    assert migrations.include_name(table, "table", {})


class _FakeEngine:
    def connect(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.mark.parametrize("current, starts", [("HEAD", True), ("from_a_newer_release", True), (None, False)])
def test_startup_guard(monkeypatch, current, starts):
    revision = migrations._script().get_current_head() if current == "HEAD" else current
    monkeypatch.setattr(migrations, "_current_revision", lambda conn: revision)
    if starts:
        migrations.assert_schema_current(_FakeEngine())
    else:
        with pytest.raises(migrations.SchemaError, match="migrate_db"):
            migrations.assert_schema_current(_FakeEngine())

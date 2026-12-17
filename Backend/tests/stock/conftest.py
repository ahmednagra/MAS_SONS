# tests/stock/conftest.py
import pytest
from sqlalchemy.orm import Session


@pytest.fixture
def db():
    """A session inside one outer transaction that is rolled back, so even committed work leaves no trace."""
    try:
        from config.database import engine
        connection = engine.connect()
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"database unreachable: {exc}")
    outer = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint", autoflush=False)
    yield session
    session.close()
    outer.rollback()
    connection.close()

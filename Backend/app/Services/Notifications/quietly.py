# app/Services/Notifications/quietly.py
# For alerts sent after something is already saved.
from contextlib import contextmanager

from sqlalchemy.orm import Session

from app.Utils.Logger import logger


@contextmanager
def quietly(what: str, db: Session):
    """A failed alert must not turn saved work into an error: the person would send it again."""
    try:
        yield
    except Exception as e:
        db.rollback()
        logger.error(f"{what} was saved, but its notification failed: {e}")

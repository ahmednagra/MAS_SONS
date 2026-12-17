# app/Models/unit_status_history.py
# unit_status_history — who moved a unit to which status, when and why. Append-only, kept permanently.
from sqlalchemy import Column, BigInteger, Text, TIMESTAMP, ForeignKey, Index, func
from sqlalchemy.orm import relationship

from app.Models.base import Base


class UnitStatusHistory(Base):
    """One row per status change. Unlike audit_logs, never expired: it is the record of what we were offered and declined."""

    __tablename__ = "unit_status_history"

    id = Column(BigInteger, primary_key=True)
    unit_id = Column(BigInteger, ForeignKey("units.id"), nullable=False)
    from_status = Column(Text, nullable=False)
    to_status = Column(Text, nullable=False)
    note = Column(Text)
    changed_by = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"))
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    changed_by_user = relationship("User", foreign_keys=[changed_by])

    __table_args__ = (Index("idx_unit_status_history_unit", "unit_id", "id"),)

# app/Models/unit_costs.py
# unit_costs — money spent on a unit after agreeing to buy it: haulage, repair, fees. Yen, tax included, staff only.
from sqlalchemy import Column, BigInteger, Date, Text, TIMESTAMP, ForeignKey, CheckConstraint, Index, func

from app.Models.base import Base


class UnitCost(Base):
    """One expense line. Removed lines are soft-deleted so totals can be explained later."""

    __tablename__ = "unit_costs"

    id = Column(BigInteger, primary_key=True)
    unit_id = Column(BigInteger, ForeignKey("units.id"), nullable=False)
    category = Column(Text, nullable=False)
    amount_jpy = Column(BigInteger, nullable=False)
    incurred_on = Column(Date, nullable=False)
    note = Column(Text)
    created_by = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"))
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    deleted_at = Column(TIMESTAMP(timezone=True))
    deleted_by = Column(BigInteger, ForeignKey("users.id"))

    __table_args__ = (
        CheckConstraint(
            "category IN ('transport','repair','inspection','auction_fee','recycling_fee','storage','export','other')",
            name="ck_unit_costs_category",
        ),
        CheckConstraint("amount_jpy > 0", name="ck_unit_costs_amount_positive"),
        Index("idx_unit_costs_unit", "unit_id", postgresql_where=deleted_at.is_(None)),
    )

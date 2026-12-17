# app/Models/unit_trades.py
# unit_trades — what a unit was offered for, what we paid and what we got. One row per unit, yen, staff only.
from sqlalchemy import Column, BigInteger, Date, Text, TIMESTAMP, ForeignKey, CheckConstraint, Index, func
from sqlalchemy.orm import relationship

from app.Models.base import Base


class UnitTrade(Base):
    """Offer, purchase and sale price side by side for the life of the unit (ADR 0001, Decision 1). Amounts include tax."""

    __tablename__ = "unit_trades"

    id = Column(BigInteger, primary_key=True)
    unit_id = Column(BigInteger, ForeignKey("units.id"), nullable=False)
    party_id = Column(BigInteger, ForeignKey("parties.id"))  # empty only for stock owned before this system
    channel = Column(Text)
    asking_price_jpy = Column(BigInteger)
    offer_price_jpy = Column(BigInteger)
    purchase_price_jpy = Column(BigInteger)
    purchased_on = Column(Date)
    collected_on = Column(Date)
    identity_method = Column(Text)
    sale_price_jpy = Column(BigInteger)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    unit = relationship("Unit")
    party = relationship("Party")

    __table_args__ = (
        CheckConstraint(
            "channel IN ('line','phone','web','walk_in','referral','auction','other')", name="ck_unit_trades_channel"
        ),
        CheckConstraint(
            "identity_method IN ('drivers_license','my_number_card','residence_card','other_document',"
            "'signed_statement','third_party_inquiry')",
            name="ck_unit_trades_identity_method",
        ),
        CheckConstraint(
            "least(asking_price_jpy, offer_price_jpy, purchase_price_jpy, sale_price_jpy) >= 0",
            name="ck_unit_trades_amounts_nonneg",
        ),
        Index("uq_unit_trades_unit", "unit_id", unique=True),
        Index("idx_unit_trades_party", "party_id"),
    )

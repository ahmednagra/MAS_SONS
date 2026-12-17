# app/Models/buyback_leads.py
# buyback_leads — domestic sell-to-us leads (databaseschema.md §3).
from sqlalchemy import Boolean, Column, BigInteger, Text, TIMESTAMP, ForeignKey, CheckConstraint, Index, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.Models.base import Base


class BuybackLead(Base):
    """What a seller sent through /sell, in their own words. The unit it created carries the work from there."""

    __tablename__ = "buyback_leads"

    id = Column(BigInteger, primary_key=True)
    name = Column(Text, nullable=False)
    phone = Column(Text, nullable=False)
    vehicle_or_equipment_description = Column(Text, nullable=False)
    location = Column(Text)
    is_movable = Column(Boolean)  # can it be started or moved; empty when the seller did not say
    unit_id = Column(BigInteger, ForeignKey("units.id"))  # empty only on leads from before migration 0004
    submission_id = Column(UUID(as_uuid=True))  # made by the form, so sending twice saves once
    status = Column(Text, nullable=False, server_default="new")
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    deleted_at = Column(TIMESTAMP(timezone=True))
    deleted_by = Column(BigInteger, ForeignKey("users.id"))

    deleter = relationship("User", foreign_keys=[deleted_by])
    photos = relationship("BuybackLeadPhoto", back_populates="buyback_lead")

    __table_args__ = (
        CheckConstraint("status IN ('new','contacted','closed')", name="ck_buyback_leads_status"),
        Index("idx_buyback_leads_status", "status", "created_at"),
        Index("idx_buyback_leads_created", "created_at"),
        Index("uq_buyback_leads_unit", "unit_id", unique=True),
        Index("uq_buyback_leads_submission", "submission_id", unique=True),
    )

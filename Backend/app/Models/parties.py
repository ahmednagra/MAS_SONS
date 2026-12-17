# app/Models/parties.py
# parties — people and companies we trade with. Seller is a role, not a table: the same firm may buy from us later.
from sqlalchemy import Column, BigInteger, Date, Text, TIMESTAMP, ForeignKey, CheckConstraint, Index, func
from sqlalchemy.dialects.postgresql import CITEXT

from app.Models.base import Base


class Party(Base):
    """Holds personal data: readable by buying staff only, and never in a buyer-facing response."""

    __tablename__ = "parties"

    id = Column(BigInteger, primary_key=True)
    kind = Column(Text, nullable=False, server_default="individual")
    name = Column(Text, nullable=False)  # company name when kind = 'company'
    contact_name = Column(Text)  # the person we deal with at a company
    phone = Column(Text)
    email = Column(CITEXT)
    line_id = Column(Text)
    address = Column(Text)
    occupation = Column(Text)
    date_of_birth = Column(Date)
    invoice_number = Column(Text)  # qualified invoice issuer number (T + 13 digits); empty for most private sellers
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    deleted_at = Column(TIMESTAMP(timezone=True))
    deleted_by = Column(BigInteger, ForeignKey("users.id"))

    __table_args__ = (
        CheckConstraint("kind IN ('individual','company')", name="ck_parties_kind"),
        CheckConstraint("invoice_number ~ '^T[0-9]{13}$'", name="ck_parties_invoice_number"),
        Index("idx_parties_phone", "phone", postgresql_where=deleted_at.is_(None)),
    )

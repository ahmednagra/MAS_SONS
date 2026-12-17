# app/Models/reference_terms.py
# Names shared by every unit, in English and Japanese (docs/backend/bilingual-names.md).
from sqlalchemy import (
    BigInteger, CheckConstraint, Column, ForeignKeyConstraint, Index, PrimaryKeyConstraint, Text, TIMESTAMP, UniqueConstraint, func,
)
from sqlalchemy.orm import relationship

from app.Models.base import Base


class ReferenceTerm(Base):
    """One make, model, type, fuel, drivetrain or port. Units store label_en, so it never changes once created."""

    __tablename__ = "reference_terms"

    id = Column(BigInteger, primary_key=True)
    kind = Column(Text, nullable=False)
    label_en = Column(Text, nullable=False)
    label_ja = Column(Text)
    category = Column(Text)  # NULL = used for both
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    names = relationship("ReferenceName", back_populates="term", cascade="all, delete-orphan", passive_deletes=True)

    __table_args__ = (
        CheckConstraint(
            "kind IN ('make','model','body_type','fuel_type','drivetrain','port')", name="ck_reference_terms_kind",
        ),
        CheckConstraint("category IN ('vehicle','equipment')", name="ck_reference_terms_category"),
        UniqueConstraint("id", "kind", name="uq_reference_terms_id_kind"),
        UniqueConstraint("kind", "label_en", name="uq_reference_terms_label_en"),
    )


class ReferenceName(Base):
    """Everything a term is called, both labels included. The primary key is what stops one name meaning two things."""

    __tablename__ = "reference_names"

    kind = Column(Text, nullable=False)
    key = Column(Text, nullable=False)  # name_key(name)
    term_id = Column(BigInteger, nullable=False)
    name = Column(Text, nullable=False)

    term = relationship("ReferenceTerm", back_populates="names")

    __table_args__ = (
        PrimaryKeyConstraint("kind", "key"),
        ForeignKeyConstraint(
            ["term_id", "kind"], ["reference_terms.id", "reference_terms.kind"], name="reference_names_term_fkey", ondelete="CASCADE",
        ),
        Index("idx_reference_names_term", "term_id"),
    )

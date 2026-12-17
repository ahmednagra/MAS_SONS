# app/Models/units.py
# units — the stock catalog, category-discriminated (databaseschema.md §2).
from sqlalchemy import (
    Column, BigInteger, SmallInteger, Integer, Text, Numeric, Boolean, TIMESTAMP,
    ForeignKey, CheckConstraint, Index, func, text,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import relationship

from app.Models.base import Base


class Unit(Base):
    """The stock catalog — one row per vehicle or equipment unit for sale."""

    __tablename__ = "units"

    id = Column(BigInteger, primary_key=True)
    slug = Column(Text, nullable=False)
    category = Column(Text, nullable=False)
    # Nullable from here on where first contact may not know it yet; ck_units_published_complete requires all of it to publish.
    body_type = Column(Text)
    make = Column(Text, nullable=False)
    model = Column(Text, nullable=False)
    year = Column(SmallInteger)
    color = Column(Text)
    price_usd = Column(Numeric(12, 2))
    port = Column(Text)
    mileage_km = Column(Integer)
    operating_hours = Column(Integer)
    steering_position = Column(Text)
    auction_grade = Column(Text)
    repair_history = Column(Boolean)  # NULL = nobody has checked yet; never assume "no"
    one_owner = Column(Boolean)
    auction_sheet_url = Column(Text)
    chassis_number = Column(Text)
    engine = Column(Text)
    displacement_cc = Column(Integer)
    drivetrain = Column(Text)
    fuel_type = Column(Text)
    transmission = Column(Text)
    description = Column(Text)
    # search_vector TSVECTOR GENERATED ALWAYS AS (...) STORED — a DB-generated column; mapped read-only so the ORM never tries to write it.
    search_vector = Column(TSVECTOR)
    status = Column(Text, nullable=False, server_default="draft")  # new units stay hidden until published
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    deleted_at = Column(TIMESTAMP(timezone=True))
    deleted_by = Column(BigInteger, ForeignKey("users.id"))

    deleter = relationship("User", foreign_keys=[deleted_by])
    images = relationship("UnitImage", back_populates="unit")
    unit_features = relationship("UnitFeature", back_populates="unit")

    __table_args__ = (
        CheckConstraint("category IN ('vehicle','equipment')", name="ck_units_category"),
        CheckConstraint("steering_position IN ('LHD','RHD')", name="ck_units_steering_position"),
        CheckConstraint(
            "auction_grade IN ('5','4.5','4','3.5','3','R','RA')", name="ck_units_auction_grade"
        ),
        CheckConstraint(
            "status IN ('offered','valued','declined','purchased','draft',"
            "'available','reserved','sold','unavailable','archived')",
            name="ck_units_status",
        ),
        CheckConstraint(
            "status NOT IN ('available','reserved') OR "
            "num_nulls(body_type, year, price_usd, port, auction_grade, chassis_number, description, "
            "repair_history) = 0",
            name="ck_units_published_complete",
        ),
        CheckConstraint("price_usd > 0", name="chk_units_price_positive"),
        CheckConstraint("mileage_km IS NULL OR mileage_km >= 0", name="chk_units_mileage_nonneg"),
        CheckConstraint(
            "operating_hours IS NULL OR operating_hours >= 0", name="chk_units_hours_nonneg"
        ),
        Index("idx_units_status_category", "status", "category", postgresql_where=deleted_at.is_(None)),
        Index("idx_units_make_model", "make", "model", postgresql_where=deleted_at.is_(None)),
        Index("idx_units_grade", "auction_grade", postgresql_where=deleted_at.is_(None)),
        Index(
            "idx_units_price", "price_usd",
            postgresql_where=text("deleted_at IS NULL AND status IN ('available','reserved')"),
        ),
        Index("idx_units_search_vector", "search_vector", postgresql_using="gin"),
        Index("uq_units_slug", "slug", unique=True, postgresql_where=deleted_at.is_(None)),
    )

# tests/stock/helpers.py
import uuid
from datetime import date

from sqlalchemy import select

from app.Models import Party, ReferenceTerm, Unit, UnitTrade, User


def list_make(db, make) -> None:
    """Put a made-up make on the list of names, as a published unit needs."""
    if db.execute(select(ReferenceTerm).where(ReferenceTerm.kind == "make", ReferenceTerm.label_en == make)).first() is None:
        db.add(ReferenceTerm(kind="make", label_en=make))


def make_unit(db, status, make="Lifecycle Test", **over) -> Unit:
    if make == "Lifecycle Test":
        list_make(db, make)
    fields = dict(
        slug=f"lifecycle-{uuid.uuid4().hex}", category="vehicle", body_type="Van", make=make, model="Probe",
        year=2020, price_usd=1000, port="Yokohama", auction_grade="4", chassis_number="TEST-1", description="probe",
        repair_history=False,
        status=status,
    )
    unit = Unit(**{**fields, **over})
    db.add(unit)
    db.flush()
    return unit


def make_user(db, user_type="staff", staff_role="stock_manager") -> User:
    user = User(email=f"{uuid.uuid4().hex}@example.test", full_name="Test Person", user_type=user_type,
                staff_role=staff_role if user_type == "staff" else None)
    db.add(user)
    db.flush()
    return user


def make_trade(db, unit, **over) -> UnitTrade:
    """Everything the ledger needs for a purchase."""
    party = Party(name="山田 太郎", address="茨城県下妻市1-1", occupation="会社員", date_of_birth=date(1980, 6, 15),
                  phone="090-1111-2222")
    fields = dict(unit_id=unit.id, party=party, offer_price_jpy=900_000, purchase_price_jpy=850_000,
                  purchased_on=date(2026, 6, 14), identity_method="drivers_license")
    trade = UnitTrade(**{**fields, **over})
    db.add(trade)
    db.flush()
    return trade

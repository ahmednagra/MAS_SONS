# app/Services/BuyingService.py
# Intake, seller and yen figures for a unit, and what each buying step needs before it may happen.
import re
import secrets
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.Models import Party, Unit, UnitCost, UnitTrade, User
from app.Schemas.buying import CostCreate, CostResponse, PartyResponse, TradeResponse, TradeUpdate, UnitIntake
from app.Services.LedgerService import LedgerService
from app.Services.UnitDetailsService import lock_unit
from app.Utils.Enums import UnitStatus
from app.Utils.Helpers import is_buying_staff
from app.Utils.catalog_normalize import normalize_make

JST = timezone(timedelta(hours=9))
_BEFORE_PURCHASE = (UnitStatus.OFFERED, UnitStatus.VALUED, UnitStatus.DECLINED)
# Written to the ledger at purchase; afterwards they change only through a ledger correction.
_LOCKED_BY_PURCHASE = ("seller", "offer_price_jpy", "purchase_price_jpy", "purchased_on", "identity_method")


def today_jst() -> date:
    return datetime.now(JST).date()


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def _invalid(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def _digits(phone: Optional[str]) -> str:
    return re.sub(r"\D", "", phone or "")


def _slug(make: str, model: str) -> str:
    """Readable where it can be, always unique. Names in Japanese script leave only the random part."""
    words = re.sub(r"[^a-z0-9]+", "-", f"{make} {model}".lower()).strip("-")[:80]
    return f"{words or 'unit'}-{secrets.token_hex(4)}"


class BuyingService:
    @staticmethod
    def intake(data: UnitIntake, db: Session, *, reuse_seller: bool = True) -> Unit:
        """First contact, in under a minute: what it is and who has it. The caller commits.

        reuse_seller=False for the public form: anyone can type someone else's name and phone number, and must not
        be attached to a seller whose identity we already checked."""
        if not data.already_owned and not data.seller_name:
            raise _invalid("Enter the seller's name, or say that the unit is already ours.")
        make = normalize_make(data.make)
        unit = Unit(
            slug=_slug(make, data.model), category=data.category, make=make, model=data.model, year=data.year,
            chassis_number=data.chassis_number or None,
            status=UnitStatus.DRAFT if data.already_owned else UnitStatus.OFFERED,
        )
        db.add(unit)
        db.flush()
        if not data.already_owned:
            party = BuyingService._same_seller(data.seller_name, data.seller_phone, db) if reuse_seller else None
            if party is None:
                party = Party(name=data.seller_name, phone=data.seller_phone or None)
                db.add(party)
                db.flush()
            db.add(UnitTrade(
                unit_id=unit.id, party_id=party.id, channel=data.channel, asking_price_jpy=data.asking_price_jpy,
            ))
        return unit

    @staticmethod
    def _same_seller(name: str, phone: Optional[str], db: Session) -> Optional[Party]:
        """Reuse a seller only when name and phone both match: merging two people by mistake is worse than a duplicate."""
        if not _digits(phone):
            return None
        return db.execute(
            select(Party).where(
                Party.deleted_at.is_(None), Party.name == name,
                func.regexp_replace(Party.phone, r"\D", "", "g") == _digits(phone),
            ).order_by(Party.id).limit(1)
        ).scalar_one_or_none()

    @staticmethod
    def _trade(unit_id: int, db: Session) -> Optional[UnitTrade]:
        return db.execute(
            select(UnitTrade).where(UnitTrade.unit_id == unit_id).options(joinedload(UnitTrade.party))
        ).scalar_one_or_none()

    @staticmethod
    def get(unit_id: int, db: Session) -> TradeResponse:
        unit = db.get(Unit, unit_id)
        if unit is None or unit.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found")
        trade = BuyingService._trade(unit_id, db)
        costs = db.execute(
            select(UnitCost).where(UnitCost.unit_id == unit_id, UnitCost.deleted_at.is_(None))
            .order_by(UnitCost.incurred_on, UnitCost.id)
        ).scalars().all()
        costs_total = sum(c.amount_jpy for c in costs)
        paid, got = (trade.purchase_price_jpy, trade.sale_price_jpy) if trade else (None, None)
        total = paid + costs_total if paid is not None else None
        fields = {
            f: getattr(trade, f) for f in (
                "channel", "asking_price_jpy", "offer_price_jpy", "purchase_price_jpy", "purchased_on",
                "collected_on", "identity_method", "sale_price_jpy",
            )
        } if trade else {}
        return TradeResponse(
            unit_id=unit_id, **fields,
            seller=PartyResponse.model_validate(trade.party) if trade and trade.party else None,
            purchase_locked=unit.status not in _BEFORE_PURCHASE,
            costs=[CostResponse.model_validate(c) for c in costs], costs_total_jpy=costs_total,
            total_cost_jpy=total, profit_jpy=got - total if got is not None and total is not None else None,
        )

    @staticmethod
    def update(unit_id: int, data: TradeUpdate, db: Session) -> list[str]:
        """Apply the sent fields; returns their names for the audit log, never the values (personal data)."""
        unit = lock_unit(unit_id, db)
        sent = data.model_dump(exclude_unset=True)
        if unit.status not in _BEFORE_PURCHASE and any(f in sent for f in _LOCKED_BY_PURCHASE):
            raise _conflict("This unit has been bought, so its purchase details are fixed. Correct them in the ledger.")
        if sent.get("purchased_on") and sent["purchased_on"] > today_jst():
            raise _invalid("The purchase date can't be in the future.")
        trade = BuyingService._trade(unit_id, db)
        if trade is None:
            trade = UnitTrade(unit_id=unit_id)
            db.add(trade)
        seller = sent.pop("seller", None)
        for field, value in sent.items():
            setattr(trade, field, value)
        if seller is not None:
            seller = {k: (v if v != "" else None) for k, v in seller.items()}
            if (seller.get("date_of_birth") or date.min) > today_jst():
                raise _invalid("The date of birth can't be in the future.")
            if trade.party is None:
                if not seller.get("name"):
                    raise _invalid("Enter the seller's name.")
                trade.party = Party(**{k: v for k, v in seller.items() if v is not None})
            else:
                for field, value in seller.items():
                    if value is None and field in ("name", "kind"):
                        raise _invalid(f"Enter the seller's {field}.")
                    setattr(trade.party, field, value)
        return [*sent, *(f"seller.{k}" for k in (seller or {}))]

    @staticmethod
    def add_cost(unit_id: int, data: CostCreate, staff: User, db: Session) -> UnitCost:
        lock_unit(unit_id, db)
        if data.incurred_on > today_jst():
            raise _invalid("The date can't be in the future.")
        cost = UnitCost(unit_id=unit_id, created_by=staff.id, **data.model_dump())
        db.add(cost)
        db.flush()
        return cost

    @staticmethod
    def remove_cost(unit_id: int, cost_id: int, staff: User, db: Session) -> UnitCost:
        cost = db.get(UnitCost, cost_id)
        if cost is None or cost.unit_id != unit_id or cost.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cost not found")
        cost.deleted_at = datetime.now(timezone.utc)
        cost.deleted_by = staff.id
        return cost

    @staticmethod
    def before_move(unit: Unit, target: UnitStatus, note: Optional[str], staff: User, db: Session) -> None:
        """Called by UnitStatusService with the unit locked: check what the step needs, and write the ledger."""
        if target in (UnitStatus.VALUED, UnitStatus.DECLINED, UnitStatus.PURCHASED) and not is_buying_staff(staff):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only buying staff can make this change")
        if target == UnitStatus.DECLINED and not note:
            raise _conflict("Add a note saying why it was declined. It's kept for future valuations.")
        if target not in (UnitStatus.VALUED, UnitStatus.PURCHASED, UnitStatus.SOLD):
            return
        trade = BuyingService._trade(unit.id, db)
        if target == UnitStatus.VALUED and (trade is None or trade.offer_price_jpy is None):
            raise _conflict("Save our offer in yen first.")
        if target == UnitStatus.PURCHASED:
            missing = BuyingService._missing_for_purchase(unit, trade)
            if missing:
                raise _conflict(f"The dealer ledger needs these details first: {', '.join(missing)}.")
            LedgerService.record_purchase(unit, trade, staff, db)
        if target == UnitStatus.SOLD:
            LedgerService.record_sale(unit, trade, today_jst(), staff, db)

    @staticmethod
    def _missing_for_purchase(unit: Unit, trade: Optional[UnitTrade]) -> list[str]:
        party = trade.party if trade else None
        company = party is not None and party.kind == "company"
        checks: list[tuple[str, Any]] = [
            ("purchase price", trade and trade.purchase_price_jpy is not None),
            ("purchase date", trade and trade.purchased_on),
            ("how the seller's identity was checked", trade and trade.identity_method),
            ("seller's name", party and party.name),
            ("seller's address", party and party.address),
            ("seller's occupation", party and party.occupation),
            ("chassis or serial number", unit.chassis_number),
            ("contact person at the company", party and party.contact_name) if company
            else ("seller's date of birth", party and party.date_of_birth),
        ]
        return [label for label, ok in checks if not ok]



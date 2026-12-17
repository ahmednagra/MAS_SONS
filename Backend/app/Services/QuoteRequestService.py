# app/Services/QuoteRequestService.py
# Quote requests: guest/buyer create, owner or staff read, and the itemised answer staff send.
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Sequence, Type

from fastapi import HTTPException, status
from sqlalchemy import func, select, true
from sqlalchemy.orm import Session, joinedload

from app.Models import Destination, Order, QuoteRequest, SourcingRequest, User
from app.Schemas.quote_request import (
    QuoteItems, QuoteRequestClose, QuoteRequestCreate, QuoteRequestQuote, QuoteRequestResponse, StaffQuoteList, StaffQuoteResponse,
)
from app.Services.BuyingService import today_jst
from app.Services.StockService import StockService
from app.Utils.Query import first_live, keyset_page

PAID = ("deposit_paid", "paid")
# Both forms are open to anyone and each request sends an email, so they must not be a way to flood someone's inbox.
# The server has no Redis to count in, so the tables are the limiter, as on the /sell form.
MAX_PER_EMAIL_PER_DAY = 15
MAX_PER_HOUR = 120


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def require_destination(code: str, db: Session) -> None:
    destination = db.get(Destination, code)
    if destination is None or destination.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="We don't ship to that destination yet.")


def limit_requests(email: str, db: Session) -> None:
    """Counts quote and sourcing requests together."""
    def count(since: timedelta, by_email: bool) -> int:
        return sum(db.execute(select(func.count(model.id)).where(
            model.created_at > datetime.now(timezone.utc) - since, *([model.contact_email == email] if by_email else []),
            model.sourcing_request_id.is_(None) if model is QuoteRequest else true(),
        )).scalar_one() for model in (QuoteRequest, SourcingRequest))

    if count(timedelta(days=1), True) >= MAX_PER_EMAIL_PER_DAY or count(timedelta(hours=1), False) >= MAX_PER_HOUR:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="We have received a lot of requests. Please try again later.")


def _loaded():
    return select(QuoteRequest).options(
        joinedload(QuoteRequest.unit), joinedload(QuoteRequest.destination), joinedload(QuoteRequest.quoter),
    )


def _fields(row: QuoteRequest) -> dict[str, Any]:
    return {
        **{name: getattr(row, name) for name in QuoteRequestResponse.model_fields if hasattr(row, name)},
        "unit_make": row.unit.make, "unit_model": row.unit.model, "unit_year": row.unit.year,
        "destination_name": row.destination.country_name,
    }


def units_paid_for(unit_ids: Sequence[int], db: Session) -> dict[int, int]:
    """unit_id -> the order that has a deposit or full payment for it."""
    if not unit_ids:
        return {}
    return dict(db.execute(select(Order.unit_id, Order.id).where(
        Order.unit_id.in_(unit_ids), Order.payment_status.in_(PAID), Order.cancelled_at.is_(None), Order.deleted_at.is_(None),
    )).all())


def counts_by(column, live, db: Session) -> dict[str, int]:
    return dict(db.execute(select(column, func.count()).where(live).group_by(column)).all())


class QuoteRequestService:
    @staticmethod
    def create(data: QuoteRequestCreate, user: Optional[User], db: Session) -> QuoteRequestResponse:
        StockService.require_public(data.unit_id, db)
        require_destination(data.destination_country, db)
        limit_requests(data.contact_email, db)
        row = QuoteRequest(**data.model_dump(), user_id=user.id if user else None)
        db.add(row)
        db.commit()
        return QuoteRequestResponse(**_fields(QuoteRequestService._load(row.id, db)))

    @staticmethod
    def _load(id: int, db: Session, *, lock: bool = False) -> QuoteRequest:
        stmt = _loaded().where(QuoteRequest.id == id)
        return first_live(db, stmt.with_for_update(of=QuoteRequest).execution_options(populate_existing=True) if lock else stmt, "Quote request not found")

    @staticmethod
    def get_by_id(id: int, current_user: User, db: Session) -> QuoteRequestResponse:
        row = QuoteRequestService._load(id, db)
        if current_user.user_type != "staff" and row.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your quote request")
        return QuoteRequestResponse(**_fields(row))

    @staticmethod
    def list_mine(user: User, cursor: Optional[int], limit: int, db: Session) -> list[QuoteRequestResponse]:
        stmt = _loaded().where(QuoteRequest.user_id == user.id, QuoteRequest.deleted_at.is_(None))
        rows = db.execute(keyset_page(stmt, QuoteRequest.id, cursor, limit)).scalars().all()
        return [QuoteRequestResponse(**_fields(r)) for r in rows]

    # ------------------------------------------------------------------ staff
    @staticmethod
    def _to_staff(rows: Sequence[QuoteRequest], db: Session) -> list[StaffQuoteResponse]:
        orders = dict(db.execute(select(Order.quote_request_id, Order.id).where(
            Order.quote_request_id.in_([r.id for r in rows]), Order.cancelled_at.is_(None), Order.deleted_at.is_(None),
        )).all()) if rows else {}
        taken = units_paid_for([r.unit_id for r in rows], db)
        return [
            StaffQuoteResponse(
                **_fields(r), unit_slug=r.unit.slug, unit_status=r.unit.status, unit_category=r.unit.category,
                unit_price_usd=r.unit.price_usd, unit_port=r.unit.port,
                quoted_by_name=r.quoter.full_name if r.quoter else None, close_reason=r.close_reason,
                sourcing_request_id=r.sourcing_request_id, order_id=orders.get(r.id),
                unit_taken=taken.get(r.unit_id) not in (None, orders.get(r.id)),
            ) for r in rows
        ]

    @staticmethod
    def get_for_staff(id: int, db: Session) -> StaffQuoteResponse:
        return QuoteRequestService._to_staff([QuoteRequestService._load(id, db)], db)[0]

    @staticmethod
    def list_for_staff(status_filter: Optional[str], cursor: Optional[int], limit: int, db: Session) -> StaffQuoteList:
        live = QuoteRequest.deleted_at.is_(None)
        stmt = _loaded().where(live)
        if status_filter:
            stmt = stmt.where(QuoteRequest.status == status_filter)
        rows = db.execute(keyset_page(stmt, QuoteRequest.id, cursor, limit + 1)).scalars().all()
        page = rows[:limit]
        return StaffQuoteList(
            items=QuoteRequestService._to_staff(page, db), next_cursor=page[-1].id if len(rows) > limit else None,
            counts=counts_by(QuoteRequest.status, live, db),
        )

    @staticmethod
    def _check_terms(items: QuoteItems, incoterm: str) -> None:
        """A quote has to contain what its price term promises, and nothing the buyer arranges themselves."""
        problem = None
        if incoterm == "FOB" and (items.freight or items.insurance):
            problem = "FOB doesn't include freight or insurance. Leave them empty."
        elif incoterm != "FOB" and not items.freight:
            problem = "Enter the freight. C&F and CIF prices include it."
        elif incoterm == "CFR" and items.insurance:
            problem = "C&F doesn't include insurance. Leave it empty."
        elif incoterm == "CIF" and not items.insurance:
            problem = "Enter the insurance. CIF prices include it."
        if problem:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=problem)

    @staticmethod
    def quote(id: int, data: QuoteRequestQuote, staff: User, db: Session) -> StaffQuoteResponse:
        """Record the answer. The caller commits."""
        row = QuoteRequestService._load(id, db, lock=True)
        if row.status == "closed":
            raise _conflict("This request is closed. Reopen it to send a quote.")
        if row.quoted_at != data.previous_quoted_at:
            raise _conflict("A colleague has just answered this request. Reload the page to see their quote.")
        if row.unit_id in units_paid_for([row.unit_id], db):
            raise _conflict("Another buyer has already paid for this unit.")
        if row.unit.status in ("sold", "declined", "archived"):
            raise _conflict(f"This unit is {row.unit.status}, so it can't be quoted.")
        QuoteRequestService._check_terms(data.items, row.incoterm)
        items = {k: v for k, v in data.items.model_dump().items() if v}
        row.quote_items = items
        row.quoted_price_usd = round(sum(items.values()), 2)
        row.quote_message = data.message or None
        row.quote_valid_until = today_jst() + timedelta(days=data.valid_days)
        row.status, row.quoted_at, row.quoted_by = "quoted", datetime.now(timezone.utc), staff.id
        db.flush()
        db.expire(row, ["quoter"])
        return QuoteRequestService._to_staff([row], db)[0]

    @staticmethod
    def set_closed(id: int, data: QuoteRequestClose, db: Session) -> StaffQuoteResponse:
        """Close without a sale, or reopen. The caller commits."""
        row = QuoteRequestService._load(id, db, lock=True)
        current = QuoteRequestService._to_staff([row], db)[0]
        if current.order_id:
            raise _conflict(f"This request became order {current.order_id}. Cancel the order instead.")
        row.status = "closed" if data.closed else ("quoted" if row.quoted_at else "pending")
        row.close_reason = data.reason if data.closed else None
        db.flush()
        return QuoteRequestService._to_staff([row], db)[0]

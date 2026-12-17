# app/Services/SourcingRequestService.py
# Sourcing requests: guest/buyer create, owner or staff read. Staff answer by quoting one of our units.
from typing import Optional, Sequence

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.Models import QuoteRequest, SourcingRequest, Unit, User
from app.Schemas.sourcing_request import (
    SourcingOffer, SourcingOfferCreate, SourcingRequestCreate, SourcingRequestResponse, SourcingRequestStatusUpdate,
    StaffSourcingList, StaffSourcingResponse,
)
from app.Services.QuoteRequestService import counts_by, limit_requests, require_destination
from app.Utils.Query import first_live, get_live, keyset_page, to_schema

# Ours to sell. Anything earlier in its life isn't bought yet, and the rest is finished.
SELLABLE = ("purchased", "draft", "available", "reserved", "unavailable")


def _loaded():
    return select(SourcingRequest).options(joinedload(SourcingRequest.destination))


class SourcingRequestService:
    @staticmethod
    def create(data: SourcingRequestCreate, user: Optional[User], db: Session) -> SourcingRequestResponse:
        if data.destination_country:
            require_destination(data.destination_country, db)
        limit_requests(data.contact_email, db)
        row = SourcingRequest(**data.model_dump(), user_id=user.id if user else None)
        db.add(row)
        db.commit()
        db.refresh(row)
        return SourcingRequestResponse.model_validate(row)

    @staticmethod
    def get_by_id(id: int, current_user: User, db: Session) -> SourcingRequestResponse:
        row = get_live(db, SourcingRequest, id, "Sourcing request not found")
        if current_user.user_type != "staff" and row.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your sourcing request")
        return SourcingRequestResponse.model_validate(row)

    @staticmethod
    def list_mine(user: User, cursor: Optional[int], limit: int, db: Session) -> list[SourcingRequestResponse]:
        stmt = select(SourcingRequest).where(SourcingRequest.user_id == user.id, SourcingRequest.deleted_at.is_(None))
        rows = db.execute(keyset_page(stmt, SourcingRequest.id, cursor, limit)).scalars().all()
        return [SourcingRequestResponse.model_validate(r) for r in rows]

    # ------------------------------------------------------------------ staff
    @staticmethod
    def _to_staff(rows: Sequence[SourcingRequest], db: Session) -> list[StaffSourcingResponse]:
        offers: dict[int, list[SourcingOffer]] = {}
        if rows:
            for q in db.execute(
                select(QuoteRequest).options(joinedload(QuoteRequest.unit)).order_by(QuoteRequest.id)
                .where(QuoteRequest.sourcing_request_id.in_([r.id for r in rows]), QuoteRequest.deleted_at.is_(None))
            ).scalars():
                name = " ".join(str(p) for p in (q.unit.year, q.unit.make, q.unit.model) if p)
                offers.setdefault(q.sourcing_request_id, []).append(
                    SourcingOffer(quote_request_id=q.id, unit_name=name, status=q.status))
        return [
            to_schema(StaffSourcingResponse, r, offers=offers.get(r.id, []),
                      destination_name=r.destination.country_name if r.destination else None) for r in rows
        ]

    @staticmethod
    def get_for_staff(id: int, db: Session) -> StaffSourcingResponse:
        row = first_live(db, _loaded().where(SourcingRequest.id == id), "Sourcing request not found")
        return SourcingRequestService._to_staff([row], db)[0]

    @staticmethod
    def list_for_staff(status_filter: Optional[str], cursor: Optional[int], limit: int, db: Session) -> StaffSourcingList:
        live = SourcingRequest.deleted_at.is_(None)
        stmt = _loaded().where(live)
        if status_filter:
            stmt = stmt.where(SourcingRequest.status == status_filter)
        rows = db.execute(keyset_page(stmt, SourcingRequest.id, cursor, limit + 1)).scalars().all()
        page = rows[:limit]
        return StaffSourcingList(
            items=SourcingRequestService._to_staff(page, db), next_cursor=page[-1].id if len(rows) > limit else None,
            counts=counts_by(SourcingRequest.status, live, db),
        )

    @staticmethod
    def update_status(id: int, data: SourcingRequestStatusUpdate, db: Session) -> StaffSourcingResponse:
        """The caller commits."""
        row = get_live(db, SourcingRequest, id, "Sourcing request not found")
        row.status = data.status
        db.flush()
        return SourcingRequestService.get_for_staff(id, db)

    @staticmethod
    def offer(id: int, data: SourcingOfferCreate, db: Session) -> QuoteRequest:
        """Start a quote to this buyer for one of our units, published or not. The caller commits."""
        row = first_live(
            db, select(SourcingRequest).where(SourcingRequest.id == id).with_for_update(), "Sourcing request not found")
        # A pasted page address works as well as the reference alone.
        ref = data.unit_ref.split("?")[0].split("#")[0].rstrip("/").rsplit("/", 1)[-1].lower()
        unit = db.execute(select(Unit).where(Unit.slug == ref, Unit.deleted_at.is_(None))).scalar_one_or_none()
        if unit is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No unit has that reference. Copy it from the unit's page.")
        if unit.status not in SELLABLE:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"This unit is {unit.status}, so it can't be offered.")
        destination, incoterm = data.destination_country or row.destination_country, data.incoterm or row.quote_type
        if not destination or not incoterm:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Choose the destination and price term; the buyer didn't give them.")
        require_destination(destination, db)
        if db.execute(select(QuoteRequest.id).where(
            QuoteRequest.sourcing_request_id == id, QuoteRequest.unit_id == unit.id, QuoteRequest.deleted_at.is_(None),
        )).first():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This unit has already been offered to this buyer.")
        quote = QuoteRequest(
            unit_id=unit.id, user_id=row.user_id, contact_name=row.contact_name, contact_email=row.contact_email,
            contact_whatsapp=row.contact_whatsapp, destination_country=destination, incoterm=incoterm,
            notes=row.model_description, sourcing_request_id=id,
        )
        db.add(quote)
        row.status = "found"
        db.flush()
        return quote

# app/Services/BuybackLeadService.py
# Enquiries from /sell: each one is saved with its photos and an offered unit. Staff listing and status updates.
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Sequence

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.Models import BuybackLead, BuybackLeadPhoto
from app.Schemas.buyback_lead import (
    BuybackLeadCreate, BuybackLeadPhotoResponse, BuybackLeadResponse, BuybackLeadStatusUpdate,
)
from app.Core.Storage.storage_factory import get_storage_provider
from app.Schemas.buying import UnitIntake
from app.Services.BuyingService import BuyingService
from app.Services.UploadService import UploadService
from app.Utils.Logger import logger
from app.Utils.Query import children_by_parent, get_live, keyset_page, to_schema

MAX_PHOTOS = 6
# The form is open to anyone and the server has no Redis to count requests in, so the table itself is the limiter.
MAX_PER_PHONE_PER_DAY = 5
MAX_PER_HOUR = 60


def _in_words(data: BuybackLeadCreate) -> str:
    usage = f"{data.usage:,}{'km' if data.category == 'vehicle' else '時間'}" if data.usage is not None else None
    facts = " / ".join(p for p in (data.make, data.model, f"{data.year}年式" if data.year else None, usage) if p)
    return f"{facts}\n{data.message}" if data.message else facts


class BuybackLeadService:
    @staticmethod
    def submit(
        data: BuybackLeadCreate, photos: Sequence[tuple[Optional[str], bytes]], db: Session,
    ) -> tuple[BuybackLead, bool]:
        """Save one enquiry. Returns it and whether it is new; sending the same form twice returns the first. Commits."""
        # One at a time, so the duplicate check and the limits below can't be raced.
        db.execute(select(func.pg_advisory_xact_lock(func.hashtext("buyback_leads.submit"))))
        earlier = db.execute(
            select(BuybackLead).where(BuybackLead.submission_id == data.submission_id)
        ).scalar_one_or_none()
        if earlier is not None:
            return earlier, False
        BuybackLeadService._check_limits(data.phone, db)
        if len(photos) > MAX_PHOTOS:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"At most {MAX_PHOTOS} photos")
        extensions = [UploadService.validate("buyback_lead_photo", kind, content) for kind, content in photos]

        unit = BuyingService.intake(
            UnitIntake(category=data.category, make=data.make, model=data.model, year=data.year,
                       seller_name=data.name, seller_phone=data.phone, channel="web"),
            db, reuse_seller=False,
        )
        if data.category == "vehicle":
            unit.mileage_km = data.usage
        else:
            unit.operating_hours = data.usage
        lead = BuybackLead(
            name=data.name, phone=data.phone, vehicle_or_equipment_description=_in_words(data),
            location=data.location or None, is_movable=data.is_movable, unit_id=unit.id, submission_id=data.submission_id,
        )
        db.add(lead)
        db.flush()
        storage, saved = get_storage_provider(), []
        try:
            for i, ((kind, content), ext) in enumerate(zip(photos, extensions)):
                key = f"buyback_lead_photo/{uuid.uuid4().hex}.{ext}"
                saved.append(key)
                url = storage.save(key=key, content=content, content_type=kind)
                db.add(BuybackLeadPhoto(buyback_lead_id=lead.id, url=url, sort_order=i))
            db.commit()
        except Exception:
            db.rollback()
            for key in saved:
                try:
                    storage.delete(key)
                except OSError as e:
                    logger.warning(f"Could not remove {key} after a failed enquiry: {e}")
            raise
        return lead, True

    @staticmethod
    def _check_limits(phone: str, db: Session) -> None:
        def count(since: timedelta, *conditions) -> int:
            return db.execute(
                select(func.count(BuybackLead.id)).where(BuybackLead.created_at > datetime.now(timezone.utc) - since, *conditions)
            ).scalar_one()

        same_phone = func.regexp_replace(BuybackLead.phone, r"\D", "", "g") == re.sub(r"\D", "", phone)
        if count(timedelta(days=1), same_phone) >= MAX_PER_PHONE_PER_DAY or count(timedelta(hours=1)) >= MAX_PER_HOUR:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many enquiries")

    @staticmethod
    def for_unit(unit_id: int, db: Session) -> Optional[BuybackLeadResponse]:
        row = db.execute(
            select(BuybackLead).where(BuybackLead.unit_id == unit_id, BuybackLead.deleted_at.is_(None))
        ).scalar_one_or_none()
        return BuybackLeadService._to_responses([row], db)[0] if row else None

    @staticmethod
    def _to_responses(rows: Sequence[BuybackLead], db: Session) -> list[BuybackLeadResponse]:
        """Serialize a page with one batched photo query instead of one per lead."""
        photos = children_by_parent(
            db, BuybackLeadPhoto, BuybackLeadPhoto.buyback_lead_id, [r.id for r in rows], BuybackLeadPhoto.sort_order,
        )
        return [
            to_schema(BuybackLeadResponse, row, photos=[BuybackLeadPhotoResponse.model_validate(p) for p in photos.get(row.id, [])])
            for row in rows
        ]

    @staticmethod
    def get_by_id(id: int, db: Session) -> BuybackLeadResponse:
        row = get_live(db, BuybackLead, id, "Buyback lead not found")
        return BuybackLeadService._to_responses([row], db)[0]

    @staticmethod
    def list_all(cursor: Optional[int], limit: int, status_filter: Optional[str], db: Session) -> list[BuybackLeadResponse]:
        stmt = select(BuybackLead).where(BuybackLead.deleted_at.is_(None))
        if status_filter:
            stmt = stmt.where(BuybackLead.status == status_filter)
        rows = db.execute(keyset_page(stmt, BuybackLead.id, cursor, limit)).scalars().all()
        return BuybackLeadService._to_responses(rows, db)

    @staticmethod
    def update_status(id: int, data: BuybackLeadStatusUpdate, db: Session) -> BuybackLeadResponse:
        row = get_live(db, BuybackLead, id, "Buyback lead not found")
        row.status = data.status
        db.commit()
        db.refresh(row)
        return BuybackLeadService._to_responses([row], db)[0]

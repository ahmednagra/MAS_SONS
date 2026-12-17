# app/Services/UnitDetailsService.py
# The listing details of a unit: what staff may edit, and what must be filled in before buyers see it.
import re
from decimal import Decimal
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.Models import Unit
from app.Schemas.stock import UnitDetailsUpdate
from app.Services.ReferenceService import ReferenceService
from app.Utils.Enums import PUBLIC_UNIT_STATUSES
from app.Utils.catalog_normalize import has_japanese, unit_slug

# Mirrors ck_units_published_complete.
REQUIRED_TO_PUBLISH = {
    "body_type": "body type", "year": "year", "price_usd": "price", "port": "port", "auction_grade": "grade",
    "chassis_number": "chassis or serial number", "description": "description",
    "repair_history": "repair history",
}


def lock_unit(unit_id: int, db: Session) -> Unit:
    """The live unit, locked until commit so staff acting at once are handled one after the other."""
    unit = db.execute(
        select(Unit).where(Unit.id == unit_id, Unit.deleted_at.is_(None)).with_for_update()
    ).scalar_one_or_none()
    if unit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found")
    return unit


class UnitDetailsService:
    @staticmethod
    def missing_to_publish(unit: Unit, db: Session) -> list[str]:
        missing = [label for field, label in REQUIRED_TO_PUBLISH.items() if getattr(unit, field) is None]
        # Otherwise コマツ and Komatsu become two makes in the buyers' filters.
        return missing + ReferenceService.unlisted(unit, db)

    @staticmethod
    def require_publishable(unit: Unit, db: Session) -> None:
        missing = UnitDetailsService.missing_to_publish(unit, db)
        if missing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Buyers can't see this unit until these details are filled in: {', '.join(missing)}.",
            )

    @staticmethod
    def update(unit_id: int, data: UnitDetailsUpdate, db: Session) -> dict[str, Any]:
        """Apply the sent fields; returns what changed, for the audit log. The caller commits."""
        unit = lock_unit(unit_id, db)
        sent = {k: (v if v != "" else None) for k, v in data.model_dump(exclude_unset=True).items()}
        for field in ("category", "make", "model"):
            if field in sent and sent[field] is None:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=f"Enter the {field}.")
        # A name we couldn't translate gave an address like /stock/unit-3fa9c1d2 or /stock/komatsu-3fa9c1d2. Units can't be
        # published under such a name, so nobody has been given that address and it can still change.
        unnamed = re.search(r"-[0-9a-f]{8}$", unit.slug) and (
            unit.slug.startswith("unit-") or has_japanese(unit.make) or has_japanese(unit.model))
        changed: dict[str, Any] = {}
        for field, value in ReferenceService.translate(sent, db).items():
            old = getattr(unit, field)
            if (float(old) if isinstance(old, Decimal) else old) != value:
                setattr(unit, field, value)
                changed[field] = value
        if unnamed and unit.status not in PUBLIC_UNIT_STATUSES:
            slug = unit_slug(unit.make, unit.model, unit.slug[-8:])
            if slug != unit.slug:
                unit.slug = changed["slug"] = slug
        if unit.status in PUBLIC_UNIT_STATUSES:
            UnitDetailsService.require_publishable(unit, db)
        return changed

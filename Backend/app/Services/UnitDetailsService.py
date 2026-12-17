# app/Services/UnitDetailsService.py
# The listing details of a unit: what staff may edit, and what must be filled in before buyers see it.
from decimal import Decimal
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.Models import Unit
from app.Schemas.stock import UnitDetailsUpdate
from app.Utils.Enums import PUBLIC_UNIT_STATUSES
from app.Utils.catalog_normalize import normalize_unit_fields

# Mirrors ck_units_published_complete.
REQUIRED_TO_PUBLISH = {
    "body_type": "body type", "year": "year", "price_usd": "price", "port": "port", "auction_grade": "grade",
    "chassis_number": "chassis or serial number", "description": "description",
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
    def require_publishable(unit: Unit) -> None:
        missing = [label for field, label in REQUIRED_TO_PUBLISH.items() if getattr(unit, field) is None]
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
        changed: dict[str, Any] = {}
        for field, value in normalize_unit_fields(sent).items():
            old = getattr(unit, field)
            if (float(old) if isinstance(old, Decimal) else old) != value:
                setattr(unit, field, value)
                changed[field] = value
        if unit.status in PUBLIC_UNIT_STATUSES:
            UnitDetailsService.require_publishable(unit)
        return changed

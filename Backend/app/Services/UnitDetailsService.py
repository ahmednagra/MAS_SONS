# app/Services/UnitDetailsService.py
# The listing details of a unit: what staff may edit, and what must be filled in before buyers see it.
import re
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.Models import Feature, Unit, UnitFeature, User
from app.Schemas.stock import UnitDetailsUpdate, UnitFeaturesUpdate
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
    db.flush()  # the fresh read below would otherwise discard changes not written yet
    unit = db.execute(
        select(Unit).where(Unit.id == unit_id, Unit.deleted_at.is_(None)).with_for_update()
        .execution_options(populate_existing=True)  # not the copy this request loaded before it got the lock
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

    @staticmethod
    def update_features(unit_id: int, data: UnitFeaturesUpdate, staff: User, db: Session) -> dict[str, list[str]]:
        """Tick and untick features; returns what changed, for the audit log. The caller commits."""
        unit = lock_unit(unit_id, db)
        add, remove = set(data.add), set(data.remove)
        if add & remove:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="A feature can't be both added and removed.")
        features = {f.id: f for f in db.execute(
            select(Feature).where(Feature.id.in_(add | remove), Feature.deleted_at.is_(None))
        ).scalars()}
        if any(i not in features or features[i].applies_to not in (unit.category, "both") for i in add):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="The list of features has changed. Reload the page and try again.",
            )
        links = {link.feature_id: link for link in db.execute(
            select(UnitFeature).where(UnitFeature.unit_id == unit_id, UnitFeature.feature_id.in_(add | remove))
        ).scalars()}
        added = [i for i in add if i not in links or links[i].deleted_at is not None]
        removed = [i for i in remove if i in links and links[i].deleted_at is None]
        for i in added:
            if i in links:
                links[i].deleted_at, links[i].deleted_by = None, None
            else:
                db.add(UnitFeature(unit_id=unit_id, feature_id=i))
        for i in removed:
            links[i].deleted_at, links[i].deleted_by = datetime.now(timezone.utc), staff.id
        db.flush()
        changed = {"features_added": added, "features_removed": removed}
        return {k: sorted(features[i].name if i in features else str(i) for i in ids) for k, ids in changed.items() if ids}

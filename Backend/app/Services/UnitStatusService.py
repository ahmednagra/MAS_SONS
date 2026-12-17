# app/Services/UnitStatusService.py
# Moves units along their lifecycle and keeps the history (app/Utils/Enums.py holds the rules).
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.Models import Unit, UnitStatusHistory, User
from app.Schemas.stock import AdminUnitResponse, UnitStatusChangeResponse, UnitStatusUpdate
from app.Services.BuyingService import BuyingService
from app.Services.StockService import StockService
from app.Services.UnitDetailsService import UnitDetailsService, lock_unit
from app.Utils.Enums import PUBLIC_UNIT_STATUSES, UNIT_STATUS_TRANSITIONS, UnitStatus

HISTORY_LIMIT = 100


class UnitStatusService:
    @staticmethod
    def change(unit_id: int, data: UnitStatusUpdate, staff: User, db: Session) -> None:
        """Apply one allowed move. The caller commits, so the move, its history and the audit row land together."""
        unit = lock_unit(unit_id, db)
        current = UnitStatus(unit.status)
        if current != data.expected_status:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"This unit is now {current}. Reload the page to see the latest status.",
            )
        if data.status not in UNIT_STATUS_TRANSITIONS[current]:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail=f"A unit cannot go from {current} to {data.status}."
            )
        note = (data.note or "").strip() or None
        if data.status in PUBLIC_UNIT_STATUSES:
            UnitDetailsService.require_publishable(unit, db)
        BuyingService.before_move(unit, data.status, note, staff, db)
        unit.status = data.status
        db.add(UnitStatusHistory(
            unit_id=unit.id, from_status=current, to_status=data.status, note=note, changed_by=staff.id,
        ))

    @staticmethod
    def admin_detail(db: Session, *condition) -> AdminUnitResponse:
        unit = StockService.get_for_staff(db, *condition)
        rows = db.execute(
            select(UnitStatusHistory)
            .where(UnitStatusHistory.unit_id == unit.id)
            .options(joinedload(UnitStatusHistory.changed_by_user))
            .order_by(UnitStatusHistory.id.desc())
            .limit(HISTORY_LIMIT)
        ).scalars().all()
        return AdminUnitResponse(
            **unit.model_dump(),
            next_statuses=list(UNIT_STATUS_TRANSITIONS[UnitStatus(unit.status)]),
            missing_to_publish=UnitDetailsService.missing_to_publish(unit, db),
            feature_catalog=StockService.feature_catalog(unit.category, db),
            status_history=[
                UnitStatusChangeResponse(
                    id=r.id, from_status=r.from_status, to_status=r.to_status, note=r.note,
                    changed_by_name=r.changed_by_user.full_name if r.changed_by_user else None, created_at=r.created_at,
                )
                for r in rows
            ],
        )

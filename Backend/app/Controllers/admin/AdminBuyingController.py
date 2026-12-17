# app/Controllers/admin/AdminBuyingController.py
# Transactions and audit rows for the buying side. Audit rows carry field names, not sellers' personal data.
from contextlib import contextmanager
from typing import Any, Iterator

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.Models import Unit, User
from app.Schemas.buying import (
    CostCreate, LedgerCorrection, LedgerEntryResponse, TradeResponse, TradeUpdate, UnitIntake,
)
from app.Schemas.stock import AdminUnitResponse
from app.Services.BuybackLeadService import BuybackLeadService
from app.Services.BuyingService import BuyingService
from app.Services.LedgerService import LedgerService
from app.Services.UnitStatusService import UnitStatusService
from app.Utils import Audit
from app.Utils.Logger import logger


@contextmanager
def _transaction(db: Session, name: str) -> Iterator[None]:
    try:
        yield
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error in {name}: {type(e).__name__}")  # the message could quote a seller's details
        raise


def _audit(db: Session, unit_id: int, staff: User, changed: dict[str, Any], action: str = "update") -> None:
    Audit.record(
        db, entity_type="unit", entity_id=unit_id, action=action, actor_type="staff", actor_user_id=staff.id,
        changed_fields=changed,
    )


class AdminBuyingController:
    @staticmethod
    def intake(data: UnitIntake, staff: User, db: Session) -> AdminUnitResponse:
        with _transaction(db, "intake"):
            unit = BuyingService.intake(data, db)
            _audit(db, unit.id, staff, {"status": unit.status, "make": unit.make, "model": unit.model}, action="create")
        return UnitStatusService.admin_detail(db, Unit.id == unit.id)

    @staticmethod
    def get(unit_id: int, db: Session) -> TradeResponse:
        response = BuyingService.get(unit_id, db)
        response.enquiry = BuybackLeadService.for_unit(unit_id, db)
        return response

    @staticmethod
    def update(unit_id: int, data: TradeUpdate, staff: User, db: Session) -> TradeResponse:
        with _transaction(db, "buying update"):
            fields = BuyingService.update(unit_id, data, db)
            if fields:
                _audit(db, unit_id, staff, {"buying_fields": fields})
        return AdminBuyingController.get(unit_id, db)

    @staticmethod
    def add_cost(unit_id: int, data: CostCreate, staff: User, db: Session) -> TradeResponse:
        with _transaction(db, "add_cost"):
            cost = BuyingService.add_cost(unit_id, data, staff, db)
            _audit(db, unit_id, staff, {"cost_added": cost.id, "amount_jpy": cost.amount_jpy})
        return AdminBuyingController.get(unit_id, db)

    @staticmethod
    def remove_cost(unit_id: int, cost_id: int, staff: User, db: Session) -> TradeResponse:
        with _transaction(db, "remove_cost"):
            cost = BuyingService.remove_cost(unit_id, cost_id, staff, db)
            _audit(db, unit_id, staff, {"cost_removed": cost.id, "amount_jpy": cost.amount_jpy})
        return AdminBuyingController.get(unit_id, db)

    @staticmethod
    def correct_ledger(entry_id: int, data: LedgerCorrection, staff: User, db: Session) -> LedgerEntryResponse:
        with _transaction(db, "correct_ledger"):
            entry = LedgerService.correct(entry_id, data, staff, db)
            _audit(db, entry.unit_id, staff, {"ledger_corrected": entry_id, "ledger_entry": entry.id})
        return entry

# routes/api/v0/admin/buying.py
# Buying records and the dealer ledger. Everything except intake is for buying staff only.
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.Controllers.admin.AdminBuyingController import AdminBuyingController
from app.Models import User
from app.Schemas.buying import (
    CostCreate, LedgerCorrection, LedgerEntryResponse, LedgerListResponse, TradeResponse, TradeUpdate, UnitIntake,
)
from app.Schemas.stock import AdminUnitResponse
from app.Services.BuyingService import BuyingService
from app.Services.LedgerService import LedgerService
from app.Utils.Helpers import require_buying_staff, require_staff
from config.database import get_db

router = APIRouter(prefix="/admin", tags=["Admin - Buying"])


@router.post("/stock", response_model=AdminUnitResponse, status_code=status.HTTP_201_CREATED)
def add_unit(data: UnitIntake, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    """Record a unit at first contact. Any staff member may, since anyone may answer the phone."""
    return AdminBuyingController.intake(data, staff, db)


@router.get("/stock/{id}/buying", response_model=TradeResponse)
def get_buying(id: int, staff: User = Depends(require_buying_staff), db: Session = Depends(get_db)):
    return BuyingService.get(id, db)


@router.patch("/stock/{id}/buying", response_model=TradeResponse)
def update_buying(
    id: int, data: TradeUpdate, staff: User = Depends(require_buying_staff), db: Session = Depends(get_db),
):
    return AdminBuyingController.update(id, data, staff, db)


@router.post("/stock/{id}/costs", response_model=TradeResponse, status_code=status.HTTP_201_CREATED)
def add_cost(id: int, data: CostCreate, staff: User = Depends(require_buying_staff), db: Session = Depends(get_db)):
    return AdminBuyingController.add_cost(id, data, staff, db)


@router.delete("/stock/{id}/costs/{cost_id}", response_model=TradeResponse)
def remove_cost(id: int, cost_id: int, staff: User = Depends(require_buying_staff), db: Session = Depends(get_db)):
    return AdminBuyingController.remove_cost(id, cost_id, staff, db)


@router.get("/ledger", response_model=LedgerListResponse)
def list_ledger(
    start: Optional[date] = None, end: Optional[date] = None, unit_id: Optional[int] = None,
    cursor: Optional[int] = None, limit: int = Query(50, ge=1, le=100),
    staff: User = Depends(require_buying_staff), db: Session = Depends(get_db),
):
    return LedgerService.list_entries(start, end, unit_id, cursor, limit, db)


@router.get("/ledger/export")
def export_ledger(
    start: Optional[date] = None, end: Optional[date] = None,
    staff: User = Depends(require_buying_staff), db: Session = Depends(get_db),
):
    """CSV for printing or handing to the police, who may ask to see the ledger on the spot."""
    return StreamingResponse(
        LedgerService.csv_rows(start, end, db), media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="kobutsu-ledger.csv"', "Cache-Control": "no-store"},
    )


@router.post("/ledger/{id}/corrections", response_model=LedgerEntryResponse, status_code=status.HTTP_201_CREATED)
def correct_ledger_entry(
    id: int, data: LedgerCorrection, staff: User = Depends(require_buying_staff), db: Session = Depends(get_db),
):
    """Adds a corrected entry. The original stays in the ledger, marked as corrected."""
    return AdminBuyingController.correct_ledger(id, data, staff, db)

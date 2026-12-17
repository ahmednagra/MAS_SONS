# routes/api/v0/admin/quotes.py
# Buyers asking for a price on a unit, or asking us to find one.
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status as http
from sqlalchemy.orm import Session

from app.Controllers.QuoteRequestController import QuoteRequestController
from app.Controllers.SourcingRequestController import SourcingRequestController
from app.Models import User
from app.Schemas.quote_request import (
    QuoteRequestClose, QuoteRequestQuote, QuoteStatus, StaffQuoteList, StaffQuoteResponse,
)
from app.Schemas.sourcing_request import (
    SourcingOfferCreate, SourcingRequestStatusUpdate, SourcingStatus, StaffSourcingList, StaffSourcingResponse,
)
from app.Utils.Helpers import require_staff
from config.database import get_db

router = APIRouter(prefix="/admin", tags=["Admin - Quotes"])


@router.get("/quote-requests", response_model=StaffQuoteList)
def list_quote_requests(
    status: Optional[QuoteStatus] = None, cursor: Optional[int] = None, limit: int = Query(24, ge=1, le=100),
    staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    return QuoteRequestController.list_for_staff(status, cursor, limit, db)


@router.get("/quote-requests/{id}", response_model=StaffQuoteResponse)
def get_quote_request(id: int, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    return QuoteRequestController.get_for_staff(id, db)


@router.post("/quote-requests/{id}/quote", response_model=StaffQuoteResponse)
def send_quote(
    id: int, data: QuoteRequestQuote, background_tasks: BackgroundTasks,
    staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    """Save the itemised price and email it to the buyer. Sending again replaces the earlier one."""
    return QuoteRequestController.quote(id, data, staff, db, background_tasks)


@router.patch("/quote-requests/{id}/closed", response_model=StaffQuoteResponse)
def close_quote_request(id: int, data: QuoteRequestClose, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    return QuoteRequestController.set_closed(id, data, staff, db)


@router.get("/sourcing-requests", response_model=StaffSourcingList)
def list_sourcing_requests(
    status: Optional[SourcingStatus] = None, cursor: Optional[int] = None, limit: int = Query(24, ge=1, le=100),
    staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    return SourcingRequestController.list_for_staff(status, cursor, limit, db)


@router.get("/sourcing-requests/{id}", response_model=StaffSourcingResponse)
def get_sourcing_request(id: int, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    return SourcingRequestController.get_for_staff(id, db)


@router.patch("/sourcing-requests/{id}/status", response_model=StaffSourcingResponse)
def update_sourcing_status(
    id: int, data: SourcingRequestStatusUpdate, staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    return SourcingRequestController.update_status(id, data, staff, db)


@router.post("/sourcing-requests/{id}/offers", response_model=StaffQuoteResponse, status_code=http.HTTP_201_CREATED)
def offer_unit(id: int, data: SourcingOfferCreate, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    """Start a quote to this buyer for one of our units. Nothing is sent until the quote itself is."""
    return SourcingRequestController.offer(id, data, staff, db)

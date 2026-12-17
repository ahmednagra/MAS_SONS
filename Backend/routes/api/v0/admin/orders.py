# routes/api/v0/admin/orders.py
from typing import Literal, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.Controllers.admin.AdminOrderController import AdminOrderController
from app.Models import User
from app.Schemas.order import (
    OrderCancel, OrderCreateFromQuote, OrderPaymentStatusUpdate, OrderShippingStatusUpdate, StaffOrderList, StaffOrderResponse,
)
from app.Utils.Helpers import require_staff
from config.database import get_db

router = APIRouter(prefix="/admin/orders", tags=["Admin - Orders"])


@router.get("", response_model=StaffOrderList)
def list_orders(
    view: Optional[Literal["open", "finished", "cancelled"]] = None, cursor: Optional[int] = None,
    limit: int = Query(24, ge=1, le=100), staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    return AdminOrderController.list_for_staff(view, cursor, limit, db)


@router.post("/from-quote", response_model=StaffOrderResponse, status_code=status.HTTP_201_CREATED)
def create_order_from_quote(
    data: OrderCreateFromQuote, staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    """The buyer accepted. Nothing is reserved yet: that happens when the deposit is marked as paid."""
    return AdminOrderController.create_from_quote(data, staff, db)


@router.get("/{id}", response_model=StaffOrderResponse)
def get_order(id: int, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    return AdminOrderController.get_for_staff(id, db)


@router.patch("/{id}/payment-status", response_model=StaffOrderResponse)
def update_payment_status(
    id: int, data: OrderPaymentStatusUpdate, background_tasks: BackgroundTasks,
    staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    """A deposit or full payment reserves the unit and emails the buyer. 409 if another buyer has already paid for it."""
    return AdminOrderController.update_payment_status(id, data, staff, db, background_tasks)


@router.patch("/{id}/shipping-status", response_model=StaffOrderResponse)
def update_shipping_status(
    id: int, data: OrderShippingStatusUpdate, background_tasks: BackgroundTasks,
    staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    """Each new step is emailed to the buyer once."""
    return AdminOrderController.update_shipping_status(id, data, staff, db, background_tasks)


@router.post("/{id}/cancel", response_model=StaffOrderResponse)
def cancel_order(id: int, data: OrderCancel, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    """Final. Puts a reserved unit back on sale and reopens the quote. The buyer is not told: contact them yourself."""
    return AdminOrderController.cancel(id, data, staff, db)

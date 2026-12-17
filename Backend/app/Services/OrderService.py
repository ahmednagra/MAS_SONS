# app/Services/OrderService.py
# Orders: made from a quote, paid in steps, shipped, or cancelled. The deposit is what reserves the unit (Terms of Sale).
from datetime import datetime, timezone
from typing import Any, Optional, Sequence

from fastapi import HTTPException, status
from sqlalchemy import and_, func, not_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.Models import Order, OrderFulfillmentDetail, QuoteRequest, User
from app.Schemas.order import (
    OrderCancel, OrderCreateFromQuote, OrderFulfillmentDetailInput, OrderFulfillmentDetailResponse, OrderPaymentStatusUpdate,
    OrderResponse, OrderShippingStatusUpdate, StaffOrderList, StaffOrderResponse,
)
from app.Schemas.stock import UnitStatusUpdate
from app.Services.QuoteRequestService import PAID, units_paid_for
from app.Services.SourcingRequestService import SELLABLE
from app.Services.UnitDetailsService import lock_unit
from app.Services.UnitStatusService import UnitStatusService
from app.Utils.Query import first_live, keyset_page

_FINISHED = and_(Order.payment_status == "paid", Order.shipping_status == "delivered")
VIEWS = {
    "open": and_(Order.cancelled_at.is_(None), not_(_FINISHED)),
    "finished": and_(Order.cancelled_at.is_(None), _FINISHED),
    "cancelled": Order.cancelled_at.isnot(None),
}


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def _loaded():
    return select(Order).options(joinedload(Order.unit), joinedload(Order.destination), joinedload(Order.quote_request))


def _fields(row: Order, *, details: bool) -> dict[str, Any]:
    """Carries the unit's name: the buyer's own order must still show it after the unit leaves the public catalog."""
    skip = {"fulfillment_details"}
    return {
        **{name: getattr(row, name) for name in OrderResponse.model_fields if name not in skip and hasattr(row, name)},
        "unit_make": row.unit.make, "unit_model": row.unit.model, "unit_year": row.unit.year,
        "destination_name": row.destination.country_name,
        "fulfillment_details": OrderFulfillmentDetailResponse.model_validate(row.fulfillment_details)
        if details and row.fulfillment_details else None,
    }


class OrderService:
    # ---------------------------------------------------------------- reading
    @staticmethod
    def _load(id: int, db: Session, *, lock: bool = False) -> Order:
        stmt = _loaded().where(Order.id == id)
        return first_live(db, stmt.with_for_update(of=Order).execution_options(populate_existing=True) if lock else stmt, "Order not found")

    @staticmethod
    def _owned(id: int, current_user: User, db: Session) -> Order:
        row = OrderService._load(id, db)
        if current_user.user_type != "staff" and row.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your order")
        return row

    @staticmethod
    def get_by_id(id: int, current_user: User, db: Session) -> OrderResponse:
        return OrderResponse(**_fields(OrderService._owned(id, current_user, db), details=True))

    @staticmethod
    def list_mine(user: User, cursor: Optional[int], limit: int, db: Session) -> list[OrderResponse]:
        stmt = _loaded().where(Order.user_id == user.id, Order.deleted_at.is_(None))
        rows = db.execute(keyset_page(stmt, Order.id, cursor, limit)).scalars().all()
        return [OrderResponse(**_fields(r, details=False)) for r in rows]

    @staticmethod
    def _to_staff(rows: Sequence[Order], db: Session, *, details: bool) -> list[StaffOrderResponse]:
        taken = units_paid_for([r.unit_id for r in rows], db)
        return [
            StaffOrderResponse(
                **_fields(r, details=details), unit_slug=r.unit.slug, unit_status=r.unit.status, cancel_reason=r.cancel_reason,
                contact_whatsapp=r.quote_request.contact_whatsapp if r.quote_request else None,
                unit_taken=taken.get(r.unit_id) not in (None, r.id),
            ) for r in rows
        ]

    @staticmethod
    def get_for_staff(id: int, db: Session) -> StaffOrderResponse:
        return OrderService._to_staff([OrderService._load(id, db)], db, details=True)[0]

    @staticmethod
    def list_for_staff(view: Optional[str], cursor: Optional[int], limit: int, db: Session) -> StaffOrderList:
        live = Order.deleted_at.is_(None)
        stmt = _loaded().where(live, *([VIEWS[view]] if view else []))
        rows = db.execute(keyset_page(stmt, Order.id, cursor, limit + 1)).scalars().all()
        page = rows[:limit]
        counts = db.execute(select(*(func.count().filter(c) for c in VIEWS.values())).select_from(Order).where(live)).one()
        return StaffOrderList(
            items=OrderService._to_staff(page, db, details=False), next_cursor=page[-1].id if len(rows) > limit else None,
            counts=dict(zip(VIEWS, counts)),
        )

    # --------------------------------------------------- changing; callers commit
    @staticmethod
    def create_from_quote(data: OrderCreateFromQuote, db: Session) -> StaffOrderResponse:
        quote = first_live(
            db, select(QuoteRequest).where(QuoteRequest.id == data.quote_request_id).with_for_update(), "Quote request not found")
        existing = db.execute(select(Order.id).where(
            Order.quote_request_id == quote.id, Order.cancelled_at.is_(None), Order.deleted_at.is_(None))).scalar()
        if existing:
            raise _conflict(f"This quote is already order {existing}.")
        if quote.status == "closed":
            raise _conflict("This request is closed. Reopen it first.")
        unit = lock_unit(quote.unit_id, db)
        if unit.status not in SELLABLE:
            raise _conflict(f"This unit is {unit.status}, so it can't be ordered.")
        if unit.id in units_paid_for([unit.id], db):
            raise _conflict("Another buyer has already paid for this unit.")
        row = Order(
            quote_request_id=quote.id, unit_id=quote.unit_id, user_id=quote.user_id,
            contact_name=quote.contact_name, contact_email=quote.contact_email,
            final_price_usd=data.final_price_usd, incoterm=quote.incoterm, destination_country=quote.destination_country,
        )
        db.add(row)
        quote.status = "closed"
        db.flush()
        return OrderService.get_for_staff(row.id, db)

    @staticmethod
    def _changeable(id: int, db: Session) -> Order:
        row = OrderService._load(id, db, lock=True)
        if row.cancelled_at is not None:
            raise _conflict("This order is cancelled, so it can't be changed.")
        return row

    @staticmethod
    def _require_same(current: str, expected: str) -> None:
        if current != expected:
            raise _conflict("A colleague has just changed this order. Reload the page to see the latest status.")

    @staticmethod
    def update_payment_status(id: int, data: OrderPaymentStatusUpdate, staff: User, db: Session) -> tuple[StaffOrderResponse, bool]:
        """Returns the order and whether the buyer has newly paid something."""
        row = OrderService._changeable(id, db)
        OrderService._require_same(row.payment_status, data.expected_status)
        invoice = data.invoice_number or row.invoice_number
        if data.payment_status != "pending_invoice" and not invoice:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Enter the invoice number.")
        if row.shipping_status != "pending" and data.payment_status not in PAID:
            raise _conflict("Shipping has started, so at least the deposit must stay marked as paid.")
        newly_paid = data.payment_status in PAID and data.payment_status != row.payment_status and not (
            row.payment_status == "paid")
        unit = lock_unit(row.unit_id, db)
        if data.payment_status in PAID and units_paid_for([unit.id], db).get(unit.id, row.id) != row.id:
            raise _conflict("Another buyer has already paid for this unit. Contact this buyer before taking their payment.")
        was_paid = row.payment_status in PAID
        row.payment_status, row.invoice_number = data.payment_status, invoice
        try:
            db.flush()
        except IntegrityError:
            raise _conflict(f"Invoice number {invoice} is already used by another order.")
        if data.payment_status in PAID and not was_paid and unit.status == "available":
            OrderService._move_unit(unit, "reserved", f"Deposit received for order {row.id}", staff, db)
        elif was_paid and data.payment_status not in PAID:
            OrderService._release(unit, f"Payment for order {row.id} was marked as not received", staff, db)
        return OrderService._to_staff([row], db, details=True)[0], newly_paid

    @staticmethod
    def update_shipping_status(id: int, data: OrderShippingStatusUpdate, db: Session) -> tuple[StaffOrderResponse, bool]:
        """Returns the order and whether the status really changed, so the buyer is told once."""
        row = OrderService._changeable(id, db)
        if row.shipping_status == data.shipping_status:
            return OrderService._to_staff([row], db, details=True)[0], False
        OrderService._require_same(row.shipping_status, data.expected_status)
        if data.shipping_status != "pending" and row.payment_status not in PAID:
            raise _conflict("Mark the deposit as paid before booking shipping.")
        row.shipping_status = data.shipping_status
        row.shipping_status_updated_at = datetime.now(timezone.utc)
        db.flush()
        return OrderService._to_staff([row], db, details=True)[0], data.shipping_status != "pending"

    @staticmethod
    def cancel(id: int, data: OrderCancel, staff: User, db: Session) -> StaffOrderResponse:
        row = OrderService._changeable(id, db)
        if row.shipping_status not in ("pending", "booked"):
            raise _conflict("The unit is already loaded, so this order can't be cancelled here.")
        unit = lock_unit(row.unit_id, db)
        if unit.status == "sold":
            raise _conflict("The unit is marked as sold, so this order can't be cancelled.")
        had_paid = row.payment_status in PAID
        row.cancelled_at, row.cancelled_by, row.cancel_reason = datetime.now(timezone.utc), staff.id, data.reason
        if row.quote_request_id:
            quote = db.get(QuoteRequest, row.quote_request_id)
            quote.status = "quoted" if quote.quoted_at else "pending"
        db.flush()
        if had_paid:
            OrderService._release(unit, f"Order {row.id} was cancelled", staff, db)
        return OrderService._to_staff([row], db, details=True)[0]

    @staticmethod
    def _release(unit, note: str, staff: User, db: Session) -> None:
        if unit.status == "reserved":
            OrderService._move_unit(unit, "available", note, staff, db)

    @staticmethod
    def _move_unit(unit, to: str, note: str, staff: User, db: Session) -> None:
        UnitStatusService.change(unit.id, UnitStatusUpdate(status=to, expected_status=unit.status, note=note), staff, db)
        db.flush()

    @staticmethod
    def submit_fulfillment_details(
        order_id: int, data: OrderFulfillmentDetailInput, current_user: User, db: Session,
    ) -> OrderFulfillmentDetailResponse:
        order = OrderService._owned(order_id, current_user, db)
        if order.cancelled_at is not None:
            raise _conflict("This order is cancelled.")
        if current_user.user_type != "staff" and order.shipping_status not in ("pending", "booked"):
            raise _conflict("Your unit is already loaded. Contact us to change these details.")
        detail = db.execute(
            select(OrderFulfillmentDetail).where(OrderFulfillmentDetail.order_id == order.id)
        ).scalars().first()
        if detail is None:
            detail = OrderFulfillmentDetail(order_id=order.id)
            db.add(detail)
        for field, value in data.model_dump().items():
            setattr(detail, field, value or None)
        db.commit()
        db.refresh(detail)
        return OrderFulfillmentDetailResponse.model_validate(detail)

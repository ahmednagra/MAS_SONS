# app/Controllers/admin/AdminOrderController.py
from typing import Any, Callable, Optional

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.orm import Session

from app.Models import User
from app.Schemas.order import (
    OrderCancel, OrderCreateFromQuote, OrderPaymentStatusUpdate, OrderShippingStatusUpdate, StaffOrderList, StaffOrderResponse,
)
from app.Services.Notifications.NotificationService import NotificationService
from app.Services.Notifications.quietly import quietly
from app.Services.OrderService import OrderService
from app.Utils import Audit
from app.Utils.GuestContact import GuestContact
from app.Utils.Logger import logger

SHIPPING_TEXT = {
    "booked": "Booked on a vessel", "loaded": "Loaded on the vessel", "departed": "Departed Japan", "arrived": "Arrived at your port",
    "customs_clearance": "In customs clearance", "delivered": "Delivered",
}


def _tell_buyer(
    kind: str, order: StaffOrderResponse, title: str, body: str, context: dict[str, Any], db: Session, background_tasks: BackgroundTasks,
) -> None:
    unit_name = " ".join(str(p) for p in (order.unit_year, order.unit_make, order.unit_model) if p)
    with quietly(f"Order {order.id}", db):
        NotificationService.notify_buyer(
            kind,
            recipient=GuestContact(
                name=order.contact_name, email=order.contact_email, whatsapp=order.contact_whatsapp, user_id=order.user_id),
            title=title, body=body,
            email_context={
                "contact_name": order.contact_name, "order_id": order.id, "unit_name": unit_name,
                "destination": order.destination_name, **context,
            },
            action_url=f"/account/orders/{order.id}", source_entity_type="order", source_entity_id=order.id,
            db=db, background_tasks=background_tasks,
        )


class AdminOrderController:
    @staticmethod
    def _read(what: str, run: Callable):
        try:
            return run()
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in {what}: {e}")
            raise

    @staticmethod
    def list_for_staff(view: Optional[str], cursor: Optional[int], limit: int, db: Session) -> StaffOrderList:
        return AdminOrderController._read("list_for_staff", lambda: OrderService.list_for_staff(view, cursor, limit, db))

    @staticmethod
    def get_for_staff(id: int, db: Session) -> StaffOrderResponse:
        return AdminOrderController._read("get_for_staff", lambda: OrderService.get_for_staff(id, db))

    @staticmethod
    def _change(action: str, staff: User, db: Session, run: Callable, changed: Callable):
        """run() returns (order, anything); both the change and its audit row are committed together."""
        try:
            order, extra = run()
            Audit.record(
                db, entity_type="order", entity_id=order.id, action=action, actor_type="staff",
                actor_user_id=staff.id, changed_fields=changed(order),
            )
            db.commit()
            return order, extra
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in order {action}: {e}")
            raise

    @staticmethod
    def create_from_quote(data: OrderCreateFromQuote, staff: User, db: Session) -> StaffOrderResponse:
        return AdminOrderController._change(
            "create", staff, db, lambda: (OrderService.create_from_quote(data, db), None),
            lambda o: {"quote_request_id": o.quote_request_id, "final_price_usd": o.final_price_usd})[0]

    @staticmethod
    def cancel(id: int, data: OrderCancel, staff: User, db: Session) -> StaffOrderResponse:
        return AdminOrderController._change(
            "update", staff, db, lambda: (OrderService.cancel(id, data, staff, db), None),
            lambda o: {"cancelled": True, "reason": o.cancel_reason})[0]

    @staticmethod
    def update_payment_status(
        id: int, data: OrderPaymentStatusUpdate, staff: User, db: Session, background_tasks: BackgroundTasks,
    ) -> StaffOrderResponse:
        order, newly_paid = AdminOrderController._change(
            "update", staff, db, lambda: OrderService.update_payment_status(id, data, staff, db),
            lambda o: {"payment_status": o.payment_status, "invoice_number": o.invoice_number})
        if newly_paid:
            in_full = order.payment_status == "paid"
            _tell_buyer(
                "order.payment_received", order,
                f"We received your {'payment' if in_full else 'deposit'}",
                f"{'Payment in full' if in_full else 'Deposit'} received for order #{order.id}.",
                {"in_full": in_full, "invoice_number": order.invoice_number}, db, background_tasks)
        return order

    @staticmethod
    def update_shipping_status(
        id: int, data: OrderShippingStatusUpdate, staff: User, db: Session, background_tasks: BackgroundTasks,
    ) -> StaffOrderResponse:
        order, tell = AdminOrderController._change(
            "update", staff, db, lambda: OrderService.update_shipping_status(id, data, db),
            lambda o: {"shipping_status": o.shipping_status})
        if tell:
            text = SHIPPING_TEXT[order.shipping_status]
            _tell_buyer(
                "stock.shipment_update", order, f"Shipping update: {text.lower()}", f"Order #{order.id}: {text.lower()}.",
                {"shipping": text}, db, background_tasks)
        return order

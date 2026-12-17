# app/Controllers/QuoteRequestController.py
from typing import Any, Callable, Optional

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.orm import Session

from app.Models import User
from app.Schemas.quote_request import (
    QuoteRequestClose, QuoteRequestCreate, QuoteRequestQuote, QuoteRequestResponse, StaffQuoteList, StaffQuoteResponse,
)
from app.Services.Notifications.Email.EmailService import EmailService
from app.Services.Notifications.NotificationService import NotificationService
from app.Services.Notifications.quietly import quietly
from app.Services.QuoteRequestService import QuoteRequestService
from app.Utils import Audit
from app.Utils.GuestContact import GuestContact
from app.Utils.Logger import logger
from config.settings import settings

INCOTERM_NAME = {"FOB": "FOB", "CFR": "C&F", "CIF": "CIF"}
ITEM_NAME = {
    "freight": "Ocean freight", "insurance": "Marine insurance", "inspection": "Inspection", "documents": "Documents and courier",
    "other": "Other",
}


def _unit_name(r: QuoteRequestResponse) -> str:
    return " ".join(str(p) for p in (r.unit_year, r.unit_make, r.unit_model) if p)


def _email_context(r: QuoteRequestResponse) -> dict[str, Any]:
    return {
        "contact_name": r.contact_name, "contact_email": r.contact_email, "quote_request_id": r.id,
        "destination": r.destination_name, "incoterm": INCOTERM_NAME[r.incoterm], "unit_name": _unit_name(r), "notes": r.notes or "",
    }


class QuoteRequestController:
    @staticmethod
    def create(
        data: QuoteRequestCreate, user: Optional[User], db: Session, background_tasks: BackgroundTasks,
    ) -> QuoteRequestResponse:
        try:
            response = QuoteRequestService.create(data, user, db)
            Audit.record(
                db, entity_type="quote_request", entity_id=response.id, action="create",
                actor_type="buyer", actor_user_id=user.id if user else None,
            )
            db.commit()
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in create: {e}")
            raise
        with quietly(f"Quote request {response.id}", db):
            context = _email_context(response)
            EmailService.send_template_in_background(
                background_tasks, to_email=response.contact_email, template_name="quote_requests/confirmation",
                subject="We've received your quote request", context=context, user_id=response.user_id,
            )
            NotificationService.notify_staff(
                "quote_request.received", title="New quote request",
                body=f"{response.contact_name} wants a price for {_unit_name(response)} (#{response.id})",
                email_context=context, action_url=f"/admin/quotes/{response.id}",
                source_entity_type="quote_request", source_entity_id=response.id,
                db=db, background_tasks=background_tasks,
            )
        return response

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
    def get_by_id(id: int, current_user: User, db: Session) -> QuoteRequestResponse:
        return QuoteRequestController._read("get_by_id", lambda: QuoteRequestService.get_by_id(id, current_user, db))

    @staticmethod
    def list_mine(current_user: User, cursor: Optional[int], limit: int, db: Session) -> list[QuoteRequestResponse]:
        return QuoteRequestController._read("list_mine", lambda: QuoteRequestService.list_mine(current_user, cursor, limit, db))

    # ------------------------------------------------------------------ staff
    @staticmethod
    def get_for_staff(id: int, db: Session) -> StaffQuoteResponse:
        return QuoteRequestController._read("get_for_staff", lambda: QuoteRequestService.get_for_staff(id, db))

    @staticmethod
    def list_for_staff(status_filter: Optional[str], cursor: Optional[int], limit: int, db: Session) -> StaffQuoteList:
        return QuoteRequestController._read(
            "list_for_staff", lambda: QuoteRequestService.list_for_staff(status_filter, cursor, limit, db))

    @staticmethod
    def _change(id: int, staff: User, db: Session, run: Callable[[], StaffQuoteResponse], changed: Callable) -> StaffQuoteResponse:
        try:
            response = run()
            Audit.record(
                db, entity_type="quote_request", entity_id=id, action="update", actor_type="staff",
                actor_user_id=staff.id, changed_fields=changed(response),
            )
            db.commit()
            return response
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error changing quote request {id}: {e}")
            raise

    @staticmethod
    def set_closed(id: int, data: QuoteRequestClose, staff: User, db: Session) -> StaffQuoteResponse:
        return QuoteRequestController._change(
            id, staff, db, lambda: QuoteRequestService.set_closed(id, data, db),
            lambda r: {"status": r.status, "close_reason": r.close_reason})

    @staticmethod
    def quote(id: int, data: QuoteRequestQuote, staff: User, db: Session, background_tasks: BackgroundTasks) -> StaffQuoteResponse:
        response = QuoteRequestController._change(
            id, staff, db, lambda: QuoteRequestService.quote(id, data, staff, db),
            lambda r: {"status": r.status, "quoted_price_usd": r.quoted_price_usd, "quote_items": r.quote_items.model_dump()})
        with quietly(f"Quote {id}", db):
            items = response.quote_items.model_dump()
            lines = [(f"{_unit_name(response)}, FOB {response.unit_port or 'Japan'}", items["unit"])]
            lines += [(ITEM_NAME[k], items[k]) for k in ITEM_NAME if items[k]]
            NotificationService.notify_buyer(
                "quote_request.quoted",
                recipient=GuestContact(
                    name=response.contact_name, email=response.contact_email, whatsapp=response.contact_whatsapp,
                    user_id=response.user_id,
                ),
                title=f"Your quote for the {_unit_name(response)}",
                body=f"${response.quoted_price_usd:,.0f} {INCOTERM_NAME[response.incoterm]}, valid until {response.quote_valid_until:%d %b %Y}.",
                email_context={
                    **_email_context(response), "lines": lines, "total": response.quoted_price_usd,
                    "message": response.quote_message or "", "valid_until": f"{response.quote_valid_until:%d %B %Y}",
                    "can_reply": bool(settings.EMAIL_REPLY_TO),
                    "link": f"{settings.SITE_URL.rstrip('/')}/account/quotes" if settings.SITE_URL and response.user_id else "",
                },
                action_url="/account/quotes", source_entity_type="quote_request", source_entity_id=response.id,
                db=db, background_tasks=background_tasks,
            )
        return response

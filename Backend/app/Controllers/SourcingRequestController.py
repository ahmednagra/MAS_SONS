# app/Controllers/SourcingRequestController.py
from typing import Callable, Optional

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.orm import Session

from app.Models import User
from app.Schemas.quote_request import StaffQuoteResponse
from app.Schemas.sourcing_request import (
    SourcingOfferCreate, SourcingRequestCreate, SourcingRequestResponse, SourcingRequestStatusUpdate, StaffSourcingList,
    StaffSourcingResponse,
)
from app.Services.Notifications.Email.EmailService import EmailService
from app.Services.Notifications.NotificationService import NotificationService
from app.Services.Notifications.quietly import quietly
from app.Services.QuoteRequestService import QuoteRequestService
from app.Services.SourcingRequestService import SourcingRequestService
from app.Utils import Audit
from app.Utils.Logger import logger


class SourcingRequestController:
    @staticmethod
    def create(
        data: SourcingRequestCreate, user: Optional[User], db: Session, background_tasks: BackgroundTasks,
    ) -> SourcingRequestResponse:
        try:
            response = SourcingRequestService.create(data, user, db)
            Audit.record(
                db, entity_type="sourcing_request", entity_id=response.id, action="create",
                actor_type="buyer", actor_user_id=user.id if user else None,
            )
            db.commit()
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in create: {e}")
            raise
        with quietly(f"Sourcing request {response.id}", db):
            context = {
                "contact_name": response.contact_name, "contact_email": response.contact_email, "sourcing_request_id": response.id,
                "model_description": response.model_description, "make": response.make or "",
                "budget_max_usd": float(response.budget_max_usd) if response.budget_max_usd else None,
            }
            EmailService.send_template_in_background(
                background_tasks, to_email=response.contact_email, template_name="sourcing_requests/confirmation",
                subject="We're sourcing your request", context=context, user_id=response.user_id,
            )
            NotificationService.notify_staff(
                "sourcing_request.received", title="New sourcing request",
                body=f"{response.contact_name} is looking for {response.model_description[:120]} (#{response.id})",
                email_context=context, action_url=f"/admin/sourcing/{response.id}",
                source_entity_type="sourcing_request", source_entity_id=response.id,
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
    def get_by_id(id: int, current_user: User, db: Session) -> SourcingRequestResponse:
        return SourcingRequestController._read("get_by_id", lambda: SourcingRequestService.get_by_id(id, current_user, db))

    @staticmethod
    def list_mine(current_user: User, cursor: Optional[int], limit: int, db: Session) -> list[SourcingRequestResponse]:
        return SourcingRequestController._read("list_mine", lambda: SourcingRequestService.list_mine(current_user, cursor, limit, db))

    # ------------------------------------------------------------------ staff
    @staticmethod
    def get_for_staff(id: int, db: Session) -> StaffSourcingResponse:
        return SourcingRequestController._read("get_for_staff", lambda: SourcingRequestService.get_for_staff(id, db))

    @staticmethod
    def list_for_staff(status_filter: Optional[str], cursor: Optional[int], limit: int, db: Session) -> StaffSourcingList:
        return SourcingRequestController._read(
            "list_for_staff", lambda: SourcingRequestService.list_for_staff(status_filter, cursor, limit, db))

    @staticmethod
    def _change(id: int, staff: User, db: Session, run: Callable, changed: Callable):
        try:
            result = run()
            Audit.record(
                db, entity_type="sourcing_request", entity_id=id, action="update", actor_type="staff",
                actor_user_id=staff.id, changed_fields=changed(result),
            )
            db.commit()
            return result
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error changing sourcing request {id}: {e}")
            raise

    @staticmethod
    def update_status(id: int, data: SourcingRequestStatusUpdate, staff: User, db: Session) -> StaffSourcingResponse:
        return SourcingRequestController._change(
            id, staff, db, lambda: SourcingRequestService.update_status(id, data, db), lambda r: {"status": r.status})

    @staticmethod
    def offer(id: int, data: SourcingOfferCreate, staff: User, db: Session) -> StaffQuoteResponse:
        """The buyer hears about it when the quote itself is sent."""
        quote = SourcingRequestController._change(
            id, staff, db, lambda: SourcingRequestService.offer(id, data, db),
            lambda q: {"status": "found", "offered_unit_id": q.unit_id, "quote_request_id": q.id})
        return QuoteRequestService.get_for_staff(quote.id, db)

# app/Controllers/BuybackLeadController.py
from typing import Optional

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.orm import Session

from app.Models import BuybackLead, Unit, User
from app.Schemas.buyback_lead import (
    BuybackLeadCreate, BuybackLeadReceipt, BuybackLeadResponse, BuybackLeadStatusUpdate,
)
from app.Services.Notifications.NotificationService import NotificationService
from app.Services.BuybackLeadService import BuybackLeadService
from app.Utils import Audit
from app.Utils.Logger import logger


class BuybackLeadController:
    @staticmethod
    def submit(
        data: BuybackLeadCreate, photos: list[tuple[Optional[str], bytes]], db: Session, background_tasks: BackgroundTasks,
    ) -> BuybackLeadReceipt:
        try:
            lead, is_new = BuybackLeadService.submit(data, photos, db)
            receipt = BuybackLeadReceipt(reference=lead.id)
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in submit: {type(e).__name__}")  # the message could quote the seller's details
            raise
        if is_new:
            BuybackLeadController._announce(lead, data, db, background_tasks)
        return receipt

    @staticmethod
    def _announce(lead: BuybackLead, data: BuybackLeadCreate, db: Session, background_tasks: BackgroundTasks) -> None:
        """Tell staff. The enquiry is already saved, so a failure here must not tell the seller it was lost."""
        try:
            Audit.record(db, entity_type="buyback_lead", entity_id=lead.id, action="create", actor_type="buyer")
            db.commit()
            # Goes to all staff, so it names the unit and not the seller.
            what = f"{data.make} {data.model}"
            slug = db.get(Unit, lead.unit_id).slug
            NotificationService.notify_staff(
                "buyback_lead.received", title=f"New offer: {what}",
                body=f"Enquiry {lead.id} came in through the website.",
                email_context={"buyback_lead_id": lead.id, "what": what},
                action_url=f"/admin/stock/{slug}", source_entity_type="buyback_lead", source_entity_id=lead.id,
                db=db, background_tasks=background_tasks,
            )
        except Exception as e:
            db.rollback()
            logger.error(f"Enquiry {data.submission_id} saved, but staff were not notified: {type(e).__name__}")

    @staticmethod
    def get_by_id(id: int, db: Session) -> BuybackLeadResponse:
        try:
            return BuybackLeadService.get_by_id(id, db)
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in get_by_id: {e}")
            raise

    @staticmethod
    def list_all(cursor: Optional[int], limit: int, status_filter: Optional[str], db: Session) -> list[BuybackLeadResponse]:
        try:
            return BuybackLeadService.list_all(cursor, limit, status_filter, db)
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in list_all: {e}")
            raise

    @staticmethod
    def update_status(id: int, data: BuybackLeadStatusUpdate, staff: User, db: Session) -> BuybackLeadResponse:
        try:
            response = BuybackLeadService.update_status(id, data, db)
            Audit.record(
                db, entity_type="buyback_lead", entity_id=response.id, action="update",
                actor_type="staff", actor_user_id=staff.id, changed_fields={"status": response.status},
            )
            db.commit()
            return response
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in update_status: {e}")
            raise

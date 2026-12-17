# app/Controllers/ReferenceController.py
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.Models import User
from app.Schemas.reference import StaffTermResponse, TermCreate, TermResponse, TermUpdate
from app.Services.ReferenceService import ReferenceService
from app.Utils import Audit
from app.Utils.Logger import logger


class ReferenceController:
    @staticmethod
    def list_public(db: Session) -> list[TermResponse]:
        try:
            return ReferenceService.list_public(db)
        except Exception as e:
            logger.error(f"Error in list_public: {e}")
            raise

    @staticmethod
    def list_for_staff(kind: str, db: Session) -> list[StaffTermResponse]:
        try:
            return ReferenceService.list_for_staff(kind, db)
        except Exception as e:
            logger.error(f"Error in list_for_staff: {e}")
            raise

    @staticmethod
    def create(data: TermCreate, staff: User, db: Session) -> StaffTermResponse:
        return ReferenceController._change("create", staff, db, lambda: ReferenceService.create(data, db))

    @staticmethod
    def update(id: int, data: TermUpdate, staff: User, db: Session) -> StaffTermResponse:
        return ReferenceController._change("update", staff, db, lambda: ReferenceService.update(id, data, db))

    @staticmethod
    def delete(id: int, staff: User, db: Session) -> None:
        def run():
            term = ReferenceService.delete(id, db)
            return term, {"kind": term.kind, "label_en": term.label_en}
        ReferenceController._change("delete", staff, db, run)

    @staticmethod
    def _change(action: str, staff: User, db: Session, run):
        try:
            result, changed = run()
            Audit.record(
                db, entity_type="reference_term", entity_id=result.id, action=action, actor_type="staff",
                actor_user_id=staff.id, changed_fields=changed,
            )
            db.commit()
            return result
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in reference {action}: {e}")
            raise

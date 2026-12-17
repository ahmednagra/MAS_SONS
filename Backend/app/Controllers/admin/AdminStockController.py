# app/Controllers/admin/AdminStockController.py
from fastapi import HTTPException
from sqlalchemy.orm import Session

from typing import Optional

from app.Models import Unit, User
from app.Schemas.stock import (
    AdminUnitResponse, StaffStockListResponse, StaffUnitResponse, StockSearchParams, UnitDetailsUpdate, UnitFeaturesUpdate,
    UnitImageResponse, UnitPhotoOrder, UnitPhotoUpdate, UnitStatusUpdate,
)
from app.Services.StockService import StockService
from app.Services.UnitDetailsService import UnitDetailsService
from app.Services.UnitStatusService import UnitStatusService
from app.Services.UploadService import UploadService
from app.Utils import Audit
from app.Utils.Enums import UnitStatus
from app.Utils.Logger import logger


class AdminStockController:
    @staticmethod
    def search(params: StockSearchParams, statuses: Optional[list[UnitStatus]], db: Session) -> StaffStockListResponse:
        try:
            return StockService.search_for_staff(params, statuses, db)
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in admin search: {e}")
            raise

    @staticmethod
    def get_by_slug(slug: str, db: Session) -> AdminUnitResponse:
        try:
            return UnitStatusService.admin_detail(db, Unit.slug == slug)
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in admin get_by_slug: {e}")
            raise

    @staticmethod
    def change_status(id: int, data: UnitStatusUpdate, staff: User, db: Session) -> AdminUnitResponse:
        try:
            UnitStatusService.change(id, data, staff, db)
            Audit.record(
                db, entity_type="unit", entity_id=id, action="update", actor_type="staff", actor_user_id=staff.id,
                changed_fields={"status": {"from": data.expected_status, "to": data.status}},
            )
            db.commit()
            return UnitStatusService.admin_detail(db, Unit.id == id)
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in change_status: {e}")
            raise

    @staticmethod
    def update_details(id: int, data: UnitDetailsUpdate, staff: User, db: Session) -> AdminUnitResponse:
        try:
            changed = UnitDetailsService.update(id, data, db)
            if changed:
                Audit.record(
                    db, entity_type="unit", entity_id=id, action="update", actor_type="staff",
                    actor_user_id=staff.id, changed_fields=changed,
                )
            db.commit()
            return UnitStatusService.admin_detail(db, Unit.id == id)
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in update_details: {e}")
            raise

    @staticmethod
    def update_features(id: int, data: UnitFeaturesUpdate, staff: User, db: Session) -> AdminUnitResponse:
        try:
            changed = UnitDetailsService.update_features(id, data, staff, db)
            if changed:
                Audit.record(
                    db, entity_type="unit", entity_id=id, action="update", actor_type="staff",
                    actor_user_id=staff.id, changed_fields=changed,
                )
            db.commit()
            return UnitStatusService.admin_detail(db, Unit.id == id)
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in update_features: {e}")
            raise

    @staticmethod
    def add_photo(
        id: int, *, content: bytes, content_type: Optional[str], photo_type: str,
        sort_order: Optional[int], alt_text: Optional[str], staff: User, db: Session,
    ) -> UnitImageResponse:
        try:
            image, created = UploadService.attach_unit_photo(
                id, content=content, content_type=content_type, photo_type=photo_type,
                sort_order=sort_order, alt_text=alt_text, db=db,
            )
            if created:
                Audit.record(
                    db, entity_type="unit", entity_id=id, action="update", actor_type="staff",
                    actor_user_id=staff.id, changed_fields={"image_added": image.id, "photo_type": photo_type},
                )
            db.commit()
            return image
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in add_photo: {e}")
            raise

    @staticmethod
    def remove_photo(id: int, image_id: int, staff: User, db: Session) -> None:
        try:
            UploadService.remove_unit_photo(id, image_id, actor_user_id=staff.id, db=db)
            Audit.record(
                db, entity_type="unit", entity_id=id, action="update", actor_type="staff",
                actor_user_id=staff.id, changed_fields={"image_removed": image_id},
            )
            db.commit()
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in remove_photo: {e}")
            raise

    @staticmethod
    def restore_photo(id: int, image_id: int, staff: User, db: Session) -> UnitImageResponse:
        try:
            image = UploadService.restore_unit_photo(id, image_id, db)
            Audit.record(
                db, entity_type="unit", entity_id=id, action="update", actor_type="staff",
                actor_user_id=staff.id, changed_fields={"image_restored": image_id},
            )
            db.commit()
            return image
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in restore_photo: {e}")
            raise

    @staticmethod
    def set_photo_type(id: int, image_id: int, data: UnitPhotoUpdate, staff: User, db: Session) -> UnitImageResponse:
        try:
            image = UploadService.set_unit_photo_type(id, image_id, data.photo_type, db)
            Audit.record(
                db, entity_type="unit", entity_id=id, action="update", actor_type="staff",
                actor_user_id=staff.id, changed_fields={"image_id": image_id, "photo_type": data.photo_type},
            )
            db.commit()
            return image
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in set_photo_type: {e}")
            raise

    @staticmethod
    def reorder_photos(id: int, data: UnitPhotoOrder, staff: User, db: Session) -> list[UnitImageResponse]:
        try:
            images = UploadService.reorder_unit_photos(id, data.image_ids, db)
            Audit.record(
                db, entity_type="unit", entity_id=id, action="update", actor_type="staff",
                actor_user_id=staff.id, changed_fields={"image_order": data.image_ids},
            )
            db.commit()
            return images
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in reorder_photos: {e}")
            raise

    @staticmethod
    def set_auction_sheet(id: int, *, content: bytes, content_type: Optional[str], staff: User, db: Session) -> StaffUnitResponse:
        try:
            url, replaced = UploadService.attach_unit_auction_sheet(id, content=content, content_type=content_type, db=db)
            Audit.record(
                db, entity_type="unit", entity_id=id, action="update", actor_type="staff",
                actor_user_id=staff.id, changed_fields={"auction_sheet_url": url},
            )
            db.commit()
            UploadService.delete_file(replaced)
            return StockService.get_for_staff(db, Unit.id == id)
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in set_auction_sheet: {e}")
            raise

    @staticmethod
    def remove_auction_sheet(id: int, staff: User, db: Session) -> None:
        try:
            removed = UploadService.remove_unit_auction_sheet(id, db)
            Audit.record(
                db, entity_type="unit", entity_id=id, action="update", actor_type="staff",
                actor_user_id=staff.id, changed_fields={"auction_sheet_url": None},
            )
            db.commit()
            UploadService.delete_file(removed)
        except HTTPException:
            db.rollback()
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error in remove_auction_sheet: {e}")
            raise

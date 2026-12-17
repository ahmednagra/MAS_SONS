# routes/api/v0/admin/stock.py
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.Controllers.admin.AdminStockController import AdminStockController
from app.Core.Storage.uploads import read_bounded
from app.Models import User
from app.Schemas.stock import (
    AdminUnitResponse, StaffStockListResponse, StaffUnitResponse, StockSearchParams, UnitDetailsUpdate, UnitFeaturesUpdate,
    UnitImageResponse, UnitPhotoOrder, UnitPhotoUpdate, UnitStatusUpdate,
)
from app.Utils.Enums import UnitStatus
from app.Utils.Helpers import require_staff
from config.database import get_db

router = APIRouter(prefix="/admin/stock", tags=["Admin - Stock"])


@router.get("", response_model=StaffStockListResponse)
def list_units(
    params: StockSearchParams = Depends(), status: Optional[list[UnitStatus]] = Query(default=None),
    staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    """Every unit whatever its status; repeat ?status= to narrow."""
    return AdminStockController.search(params, status, db)


@router.get("/{slug}", response_model=AdminUnitResponse)
def get_unit_for_staff(slug: str, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    return AdminStockController.get_by_slug(slug, db)


@router.patch("/{id}/status", response_model=AdminUnitResponse)
def change_unit_status(
    id: int, data: UnitStatusUpdate, staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    """Move a unit along its lifecycle. 409 if the move is not allowed or someone else moved it first."""
    return AdminStockController.change_status(id, data, staff, db)


@router.patch("/{id}", response_model=AdminUnitResponse)
def update_unit_details(
    id: int, data: UnitDetailsUpdate, staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    """Change what the website says about a unit, price included. Only the fields sent are touched."""
    return AdminStockController.update_details(id, data, staff, db)


@router.patch("/{id}/features", response_model=AdminUnitResponse)
def update_unit_features(
    id: int, data: UnitFeaturesUpdate, staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    """Tick or untick equipment features. Sending the same change twice is harmless."""
    return AdminStockController.update_features(id, data, staff, db)


@router.post("/{id}/images", response_model=UnitImageResponse, status_code=status.HTTP_201_CREATED)
def add_unit_photo(
    id: int,
    file: UploadFile = File(...),
    photo_type: str = Form("exterior"),
    sort_order: Optional[int] = Form(None),
    alt_text: Optional[str] = Form(None),
    staff: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    """Attach one gallery photo (jpeg/png/webp, <=10 MB). Idempotent per file content."""
    return AdminStockController.add_photo(
        id, content=read_bounded(file), content_type=file.content_type, photo_type=photo_type,
        sort_order=sort_order, alt_text=alt_text, staff=staff, db=db,
    )


@router.delete("/{id}/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_unit_photo(id: int, image_id: int, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    AdminStockController.remove_photo(id, image_id, staff, db)


@router.post("/{id}/images/{image_id}/restore", response_model=UnitImageResponse)
def restore_unit_photo(id: int, image_id: int, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    """Undo a removal."""
    return AdminStockController.restore_photo(id, image_id, staff, db)


@router.patch("/{id}/images/{image_id}", response_model=UnitImageResponse)
def set_unit_photo_type(
    id: int, image_id: int, data: UnitPhotoUpdate, staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    return AdminStockController.set_photo_type(id, image_id, data, staff, db)


@router.put("/{id}/images/order", response_model=list[UnitImageResponse])
def reorder_unit_photos(
    id: int, data: UnitPhotoOrder, staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    """Send every photo id in its new order. 409 if a photo was added or removed in the meantime."""
    return AdminStockController.reorder_photos(id, data, staff, db)


@router.put("/{id}/auction-sheet", response_model=StaffUnitResponse)
def set_unit_auction_sheet(
    id: int, file: UploadFile = File(...), staff: User = Depends(require_staff), db: Session = Depends(get_db),
):
    """Replace the unit's auction inspection sheet (pdf/jpeg/png, <=10 MB)."""
    return AdminStockController.set_auction_sheet(
        id, content=read_bounded(file), content_type=file.content_type, staff=staff, db=db,
    )


@router.delete("/{id}/auction-sheet", status_code=status.HTTP_204_NO_CONTENT)
def remove_unit_auction_sheet(id: int, staff: User = Depends(require_staff), db: Session = Depends(get_db)):
    """Take the sheet off the website and delete the file."""
    AdminStockController.remove_auction_sheet(id, staff, db)

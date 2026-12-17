# app/Services/UploadService.py
# The one service that writes files into storage (Core/Storage) — for every purpose.
import hashlib
import uuid
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Optional

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.Core.Storage.storage_constants import ALLOWED_CONTENT_TYPES, MAX_UPLOAD_SIZE_BYTES
from app.Core.Storage.storage_factory import get_storage_provider
from app.Models import UnitImage
from app.Schemas.stock import UnitImageResponse
from app.Schemas.upload import UploadResponse
from app.Services.UnitDetailsService import lock_unit
from app.Utils.Logger import logger

PHOTO_TYPES = ("exterior", "interior", "engine_bay", "undercarriage", "odometer", "other")
MAX_PHOTOS_PER_UNIT = 60

_EXTENSION = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "application/pdf": "pdf"}

# Leading bytes for every content type any purpose allows.
_MAGIC = {
    "image/jpeg": b"\xff\xd8\xff",
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/webp": b"RIFF",  # + "WEBP" at offset 8, checked below
    "application/pdf": b"%PDF-",
}


def _matches_magic(content_type: str, content: bytes) -> bool:
    prefix = _MAGIC.get(content_type)
    if prefix is None or not content.startswith(prefix):
        return False
    if content_type == "image/webp":
        return content[8:12] == b"WEBP"
    return True


def _content_key(unit_id: int, folder: str, content: bytes, ext: str) -> str:
    """Content-addressed key: the same bytes always map to the same object, which is what makes re-uploading a catalog photo idempotent."""
    digest = hashlib.sha256(content).hexdigest()[:20]
    return str(PurePosixPath("units") / str(unit_id) / folder / f"{digest}.{ext}")


class UploadService:
    # ------------------------------------------------------------------ shared
    @staticmethod
    def validate(purpose: str, content_type: Optional[str], content: bytes) -> str:
        """Enforce purpose allow-list, size bound, and magic bytes."""
        allowed = ALLOWED_CONTENT_TYPES.get(purpose)
        if allowed is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown upload purpose")
        if content_type not in allowed:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported content type for {purpose}")
        if not content:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file")
        if len(content) > MAX_UPLOAD_SIZE_BYTES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File too large")
        if not _matches_magic(content_type, content):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File content does not match its declared type")
        return _EXTENSION[content_type]

    # ---------------------------------------------------------------- detached
    @staticmethod
    def upload(purpose: str, file: UploadFile, content: bytes) -> UploadResponse:
        """POST /uploads — store now, attach later via a `photo_urls` field."""
        ext = UploadService.validate(purpose, file.content_type, content)
        key = f"{purpose}/{uuid.uuid4().hex}.{ext}"
        url = get_storage_provider().save(key=key, content=content, content_type=file.content_type)
        return UploadResponse(url=url, key=key)

    # ---------------------------------------------------------------- attached
    # Every change below locks the unit first, so staff working on the same gallery can't break its order or the cap.
    @staticmethod
    def _photos(unit_id: int, db: Session) -> list[UnitImage]:
        return list(db.execute(
            select(UnitImage).where(UnitImage.unit_id == unit_id, UnitImage.deleted_at.is_(None))
            .order_by(UnitImage.sort_order, UnitImage.id)
        ).scalars())

    @staticmethod
    def _photo(unit_id: int, image_id: int, db: Session, *, removed: bool = False) -> UnitImage:
        image = db.get(UnitImage, image_id)
        if image is None or image.unit_id != unit_id or (image.deleted_at is not None) != removed:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found. Reload the page.")
        return image

    @staticmethod
    def _require_room(photos: list[UnitImage]) -> None:
        if len(photos) >= MAX_PHOTOS_PER_UNIT:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"A unit can have at most {MAX_PHOTOS_PER_UNIT} photos.")

    @staticmethod
    def attach_unit_photo(
        unit_id: int, *, content: bytes, content_type: Optional[str], photo_type: str,
        sort_order: Optional[int], alt_text: Optional[str], db: Session,
    ) -> tuple[UnitImageResponse, bool]:
        """Store one gallery photo and its unit_images row."""
        if photo_type not in PHOTO_TYPES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"photo_type must be one of {', '.join(PHOTO_TYPES)}")
        ext = UploadService.validate("unit_photo", content_type, content)
        lock_unit(unit_id, db)
        photos = UploadService._photos(unit_id, db)
        storage, key = get_storage_provider(), _content_key(unit_id, photo_type, content, ext)
        if sort_order is None:
            sort_order = max((p.sort_order for p in photos), default=-1) + 1

        url = storage.url(key)
        existing = db.execute(select(UnitImage).where(UnitImage.unit_id == unit_id, UnitImage.url == url)).scalars().first()
        if existing is not None and existing.deleted_at is None:
            return UnitImageResponse.model_validate(existing), False
        UploadService._require_room(photos)
        storage.save(key=key, content=content, content_type=content_type)
        if existing is not None:  # adding a removed photo again brings it back, at the end
            existing.deleted_at, existing.deleted_by = None, None
            existing.photo_type, existing.sort_order = photo_type, sort_order
            db.flush()
            return UnitImageResponse.model_validate(existing), True
        image = UnitImage(unit_id=unit_id, url=url, photo_type=photo_type, alt_text=alt_text, sort_order=sort_order)
        db.add(image)
        db.flush()
        return UnitImageResponse.model_validate(image), True

    @staticmethod
    def set_unit_photo_type(unit_id: int, image_id: int, photo_type: str, db: Session) -> UnitImageResponse:
        lock_unit(unit_id, db)
        image = UploadService._photo(unit_id, image_id, db)
        image.photo_type = photo_type
        db.flush()
        return UnitImageResponse.model_validate(image)

    @staticmethod
    def reorder_unit_photos(unit_id: int, image_ids: list[int], db: Session) -> list[UnitImageResponse]:
        lock_unit(unit_id, db)
        photos = {p.id: p for p in UploadService._photos(unit_id, db)}
        if sorted(image_ids) != sorted(photos):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="The photos have changed since you opened this page. Reload it and try again.",
            )
        for position, image_id in enumerate(image_ids):
            photos[image_id].sort_order = position
        db.flush()
        return [UnitImageResponse.model_validate(photos[i]) for i in image_ids]

    @staticmethod
    def remove_unit_photo(unit_id: int, image_id: int, *, actor_user_id: Optional[int], db: Session) -> None:
        lock_unit(unit_id, db)
        image = UploadService._photo(unit_id, image_id, db)
        # Soft delete only; the stored object is content-addressed and may be restored.
        image.deleted_at = datetime.now(timezone.utc)
        image.deleted_by = actor_user_id
        db.flush()

    @staticmethod
    def restore_unit_photo(unit_id: int, image_id: int, db: Session) -> UnitImageResponse:
        """Undo a removal. The photo goes back to where it was."""
        lock_unit(unit_id, db)
        image = UploadService._photo(unit_id, image_id, db, removed=True)
        UploadService._require_room(UploadService._photos(unit_id, db))
        image.deleted_at, image.deleted_by = None, None
        db.flush()
        return UnitImageResponse.model_validate(image)

    @staticmethod
    def attach_unit_auction_sheet(unit_id: int, *, content: bytes, content_type: Optional[str], db: Session) -> tuple[str, Optional[str]]:
        """Returns the new address and the one it replaces, for delete_file once the change is committed."""
        ext = UploadService.validate("auction_sheet", content_type, content)
        unit = lock_unit(unit_id, db)
        old = unit.auction_sheet_url
        key = _content_key(unit_id, "auction-sheet", content, ext)
        unit.auction_sheet_url = get_storage_provider().save(key=key, content=content, content_type=content_type)
        db.flush()
        return unit.auction_sheet_url, old if old != unit.auction_sheet_url else None

    @staticmethod
    def remove_unit_auction_sheet(unit_id: int, db: Session) -> str:
        """Returns the address that was removed, for delete_file once the change is committed."""
        unit = lock_unit(unit_id, db)
        old = unit.auction_sheet_url
        if old is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="This unit has no inspection sheet.")
        unit.auction_sheet_url = None
        db.flush()
        return old

    @staticmethod
    def delete_file(url: Optional[str]) -> None:
        """Really delete it: a wrong sheet can show someone's personal details. Call after the commit."""
        storage = get_storage_provider()
        key = storage.key(url) if url else None
        if key is None:
            return
        try:
            storage.delete(key)
        except OSError as e:
            logger.error(f"Could not delete {key}; remove it by hand: {e}")

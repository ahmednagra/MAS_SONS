# routes/api/v0/admin/reference.py
# A change here shows on the whole website, so buying staff only.
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.Controllers.ReferenceController import ReferenceController
from app.Models import User
from app.Schemas.reference import Kind, StaffTermResponse, TermCreate, TermUpdate
from app.Utils.Helpers import require_buying_staff
from config.database import get_db

router = APIRouter(prefix="/admin/reference", tags=["Admin - Reference"])


@router.get("", response_model=list[StaffTermResponse])
def list_terms(kind: Kind, staff: User = Depends(require_buying_staff), db: Session = Depends(get_db)):
    return ReferenceController.list_for_staff(kind, db)


@router.post("", response_model=StaffTermResponse, status_code=status.HTTP_201_CREATED)
def add_term(data: TermCreate, staff: User = Depends(require_buying_staff), db: Session = Depends(get_db)):
    """Units already waiting under one of these names are updated too. 409 if a name belongs to another entry."""
    return ReferenceController.create(data, staff, db)


@router.put("/{id}", response_model=StaffTermResponse)
def update_term(id: int, data: TermUpdate, staff: User = Depends(require_buying_staff), db: Session = Depends(get_db)):
    """Replace the Japanese name, category and other names. The English name is fixed, because units store it."""
    return ReferenceController.update(id, data, staff, db)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_term(id: int, staff: User = Depends(require_buying_staff), db: Session = Depends(get_db)):
    """409 while any unit uses it."""
    ReferenceController.delete(id, staff, db)

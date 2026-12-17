# routes/api/v0/reference.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.Controllers.ReferenceController import ReferenceController
from app.Schemas.reference import TermResponse
from config.database import get_db

router = APIRouter(prefix="/reference", tags=["Reference"])


@router.get("", response_model=list[TermResponse])
def list_terms(db: Session = Depends(get_db)):
    """Every make, common model, type, fuel, drivetrain and port, in English and Japanese."""
    return ReferenceController.list_public(db)

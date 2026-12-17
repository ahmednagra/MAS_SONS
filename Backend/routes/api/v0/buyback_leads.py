# routes/api/v0/buyback_leads.py
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.Controllers.BuybackLeadController import BuybackLeadController
from app.Core.Storage.uploads import read_bounded
from app.Schemas.buyback_lead import BuybackLeadCreate, BuybackLeadReceipt
from app.Services.BuybackLeadService import MAX_PHOTOS
from config.database import get_db

router = APIRouter(prefix="/buyback-leads", tags=["Buyback Leads"])


@router.post("", response_model=BuybackLeadReceipt, status_code=status.HTTP_201_CREATED)
def submit_buyback_lead(
    background_tasks: BackgroundTasks, details: str = Form(max_length=20_000), photos: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
):
    """The public /sell form: `details` is BuybackLeadCreate as JSON, with up to six photos beside it."""
    try:
        data = BuybackLeadCreate.model_validate_json(details)
    except ValidationError as e:
        raise RequestValidationError([{**err, "loc": ("body", *err["loc"])} for err in e.errors(include_context=False, include_input=False)])
    if len(photos) > MAX_PHOTOS:  # before reading any of them
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"At most {MAX_PHOTOS} photos")
    return BuybackLeadController.submit(data, [(p.content_type, read_bounded(p)) for p in photos], db, background_tasks)

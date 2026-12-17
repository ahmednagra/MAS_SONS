# app/Schemas/buyback_lead.py
import re
import unicodedata
from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BuybackLeadPhotoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    sort_order: int


class BuybackLeadCreate(BaseModel):
    """The /sell form. Photos travel beside it as files, never as addresses the sender could make up."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    submission_id: UUID
    category: Literal["vehicle", "equipment"]
    make: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=200)
    year: Optional[int] = Field(default=None, ge=1950, le=2100)
    usage: Optional[int] = Field(default=None, ge=0, le=10_000_000, description="Kilometres for a vehicle, hours for equipment")
    is_movable: Optional[bool] = None
    location: Optional[str] = Field(default=None, max_length=200)
    message: Optional[str] = Field(default=None, max_length=2000)
    name: str = Field(min_length=1, max_length=200)
    phone: str = Field(max_length=50)

    @field_validator("phone")
    @classmethod
    def _phone(cls, value: str) -> str:
        value = unicodedata.normalize("NFKC", value)  # full-width digits are common on Japanese keyboards
        if not re.fullmatch(r"\+?[\d\s()-]+", value) or not 10 <= len(re.sub(r"\D", "", value)) <= 15:
            raise ValueError("not a phone number")
        return value


class BuybackLeadReceipt(BaseModel):
    """All the public form gets back: a number to quote on the phone."""
    reference: int


class BuybackLeadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    unit_id: Optional[int] = None
    name: str
    phone: str
    vehicle_or_equipment_description: str
    location: Optional[str] = None
    is_movable: Optional[bool] = None
    status: str
    created_at: datetime
    photos: list[BuybackLeadPhotoResponse] = []


class BuybackLeadStatusUpdate(BaseModel):
    status: Literal["new", "contacted", "closed"]

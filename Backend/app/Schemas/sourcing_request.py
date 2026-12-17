# app/Schemas/sourcing_request.py
from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.Schemas.quote_request import CountryCode, Incoterm

SourcingStatus = Literal["pending", "sourcing", "found", "closed"]


class SourcingRequestCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    contact_name: str = Field(min_length=1, max_length=255)
    contact_email: EmailStr
    contact_whatsapp: Optional[str] = Field(default=None, max_length=50)
    make: Optional[str] = Field(default=None, max_length=100)
    model_description: str = Field(min_length=1, max_length=2000)
    min_auction_grade: Optional[Literal["5", "4.5", "4", "3.5", "3", "R", "RA"]] = None
    budget_max_usd: Optional[float] = Field(default=None, gt=0, le=10_000_000)
    destination_country: Optional[CountryCode] = None
    quote_type: Optional[Incoterm] = None
    buying_timeframe: Optional[str] = Field(default=None, max_length=60)


class SourcingRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    contact_name: str
    contact_email: str
    contact_whatsapp: Optional[str] = None
    make: Optional[str] = None
    model_description: str
    min_auction_grade: Optional[str] = None
    budget_max_usd: Optional[float] = None
    destination_country: Optional[str] = None
    quote_type: Optional[str] = None
    buying_timeframe: Optional[str] = None
    status: str
    created_at: datetime


class SourcingOffer(BaseModel):
    """A unit offered in answer, as a quote."""
    quote_request_id: int
    unit_name: str
    status: str


class StaffSourcingResponse(SourcingRequestResponse):
    destination_name: Optional[str] = None
    offers: List[SourcingOffer] = []


class StaffSourcingList(BaseModel):
    items: List[StaffSourcingResponse]
    next_cursor: Optional[int] = None
    counts: dict[str, int]


class SourcingRequestStatusUpdate(BaseModel):
    status: SourcingStatus


class SourcingOfferCreate(BaseModel):
    """Start a quote for one of our units. Destination and terms are needed only when the buyer left them out."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    unit_ref: str = Field(min_length=1, max_length=200, description="The unit's address ending, as shown on its page")
    destination_country: Optional[CountryCode] = None
    incoterm: Optional[Incoterm] = None

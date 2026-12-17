# app/Schemas/quote_request.py
from datetime import date, datetime
from typing import Annotated, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator

Incoterm = Literal["FOB", "CFR", "CIF"]
QuoteStatus = Literal["pending", "quoted", "closed"]
CountryCode = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, min_length=2, max_length=2)]
Money = Annotated[float, Field(ge=0, le=10_000_000)]


class QuoteRequestCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    unit_id: int
    contact_name: str = Field(min_length=1, max_length=255)
    contact_email: EmailStr
    contact_whatsapp: Optional[str] = Field(default=None, max_length=50)
    destination_country: CountryCode
    incoterm: Incoterm
    notes: Optional[str] = Field(default=None, max_length=2000)


class QuoteItems(BaseModel):
    """The lines of a quotation, in US dollars. The total is worked out from them, never typed."""
    model_config = ConfigDict(extra="forbid")

    unit: float = Field(gt=0, le=10_000_000)
    freight: Money = 0
    insurance: Money = 0
    inspection: Money = 0
    documents: Money = 0
    other: Money = 0


class QuoteRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    unit_id: int
    user_id: Optional[int] = None
    contact_name: str
    contact_email: str
    contact_whatsapp: Optional[str] = None
    destination_country: str
    destination_name: Optional[str] = None
    incoterm: str
    status: str
    quoted_price_usd: Optional[float] = None
    quoted_at: Optional[datetime] = None
    quote_items: Optional[QuoteItems] = None
    quote_message: Optional[str] = None
    quote_valid_until: Optional[date] = None
    notes: Optional[str] = None
    created_at: datetime
    unit_make: Optional[str] = None
    unit_model: Optional[str] = None
    unit_year: Optional[int] = None


class StaffQuoteResponse(QuoteRequestResponse):
    """What staff need to answer: the unit as it is now, and what happened to the request."""
    unit_slug: str
    unit_status: str
    unit_category: str
    unit_price_usd: Optional[float] = None
    unit_port: Optional[str] = None
    quoted_by_name: Optional[str] = None
    close_reason: Optional[str] = None
    sourcing_request_id: Optional[int] = None
    order_id: Optional[int] = None
    # Another buyer has paid for this unit, so it can't be sold to this one.
    unit_taken: bool = False


class StaffQuoteList(BaseModel):
    items: List[StaffQuoteResponse]
    next_cursor: Optional[int] = None
    counts: dict[str, int]


class QuoteRequestQuote(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    items: QuoteItems
    message: Optional[str] = Field(default=None, max_length=2000)
    valid_days: int = Field(default=7, ge=1, le=60)
    # When the page was opened this was the answer already sent, if any. A mismatch means a colleague answered meanwhile.
    previous_quoted_at: Optional[datetime] = None


class QuoteRequestClose(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    closed: bool
    reason: Optional[str] = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _reason_to_close(self):
        if self.closed and not self.reason:
            raise ValueError("Say why it is being closed")
        return self

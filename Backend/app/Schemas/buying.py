# app/Schemas/buying.py
# Buying records: sellers, yen prices, costs and the dealer ledger. Staff only; never reuse these in a buyer response.
from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.Schemas.buyback_lead import BuybackLeadResponse

Yen = Field(default=None, ge=0, le=100_000_000_000)
Channel = Literal["line", "phone", "web", "walk_in", "referral", "auction", "other"]
IdentityMethod = Literal[
    "drivers_license", "my_number_card", "residence_card", "other_document", "signed_statement", "third_party_inquiry",
]
CostCategory = Literal["transport", "repair", "inspection", "auction_fee", "recycling_fee", "storage", "export", "other"]


class _Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class PartyInput(_Input):
    kind: Optional[Literal["individual", "company"]] = None
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    contact_name: Optional[str] = Field(default=None, max_length=200)
    phone: Optional[str] = Field(default=None, max_length=50)
    email: Optional[EmailStr] = None
    line_id: Optional[str] = Field(default=None, max_length=100)
    address: Optional[str] = Field(default=None, max_length=500)
    occupation: Optional[str] = Field(default=None, max_length=200)
    date_of_birth: Optional[date] = None
    invoice_number: Optional[str] = Field(default=None, pattern=r"^T[0-9]{13}$")


class PartyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    name: str
    contact_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    line_id: Optional[str] = None
    address: Optional[str] = None
    occupation: Optional[str] = None
    date_of_birth: Optional[date] = None
    invoice_number: Optional[str] = None


class UnitIntake(_Input):
    """A new unit at first contact. Without a seller it must be stock we already own."""
    category: Literal["vehicle", "equipment"]
    make: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=200)
    year: Optional[int] = Field(default=None, ge=1950, le=2100)
    chassis_number: Optional[str] = Field(default=None, max_length=100)
    already_owned: bool = False
    seller_name: Optional[str] = Field(default=None, max_length=200)
    seller_phone: Optional[str] = Field(default=None, max_length=50)
    channel: Optional[Channel] = None
    asking_price_jpy: Optional[int] = Yen


class TradeUpdate(_Input):
    """Only the fields sent are changed."""
    seller: Optional[PartyInput] = None
    channel: Optional[Channel] = None
    asking_price_jpy: Optional[int] = Yen
    offer_price_jpy: Optional[int] = Yen
    purchase_price_jpy: Optional[int] = Yen
    purchased_on: Optional[date] = None
    collected_on: Optional[date] = None
    identity_method: Optional[IdentityMethod] = None
    sale_price_jpy: Optional[int] = Yen


class CostCreate(_Input):
    category: CostCategory
    amount_jpy: int = Field(gt=0, le=100_000_000_000)
    incurred_on: date
    note: Optional[str] = Field(default=None, max_length=500)


class CostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: str
    amount_jpy: int
    incurred_on: date
    note: Optional[str] = None


class TradeResponse(BaseModel):
    """Everything about the money side of one unit."""
    unit_id: int
    seller: Optional[PartyResponse] = None
    channel: Optional[str] = None
    asking_price_jpy: Optional[int] = None
    offer_price_jpy: Optional[int] = None
    purchase_price_jpy: Optional[int] = None
    purchased_on: Optional[date] = None
    collected_on: Optional[date] = None
    identity_method: Optional[str] = None
    sale_price_jpy: Optional[int] = None
    # True once bought: the purchase facts are in the ledger, so they change only through a correction there.
    purchase_locked: bool = False
    enquiry: Optional[BuybackLeadResponse] = Field(default=None, description="What the seller sent, if they used the website")
    costs: list[CostResponse] = []
    costs_total_jpy: int = 0
    total_cost_jpy: Optional[int] = Field(default=None, description="Purchase price plus costs; empty until the purchase price is known")
    profit_jpy: Optional[int] = Field(default=None, description="Sale price minus total cost; empty until both are known")


class LedgerEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    unit_id: int
    entry_type: str
    transaction_date: date
    item_type: str
    quantity: int
    features: str
    party_name: Optional[str] = None
    party_address: Optional[str] = None
    party_occupation: Optional[str] = None
    party_age: Optional[int] = None
    identity_method: Optional[str] = None
    price_jpy: Optional[int] = None
    corrects_entry_id: Optional[int] = None
    correction_reason: Optional[str] = None
    corrected_by_entry_id: Optional[int] = None
    created_at: datetime


class LedgerListResponse(BaseModel):
    items: list[LedgerEntryResponse]
    next_cursor: Optional[int] = None


class LedgerCorrection(_Input):
    """The right values. Fields left out are copied from the entry being corrected."""
    reason: str = Field(min_length=1, max_length=500)
    transaction_date: Optional[date] = None
    features: Optional[str] = Field(default=None, min_length=1, max_length=1000)
    party_name: Optional[str] = Field(default=None, min_length=1, max_length=400)
    party_address: Optional[str] = Field(default=None, min_length=1, max_length=500)
    party_occupation: Optional[str] = Field(default=None, min_length=1, max_length=200)
    party_age: Optional[int] = Field(default=None, ge=0, le=130)
    identity_method: Optional[IdentityMethod] = None
    price_jpy: Optional[int] = Yen

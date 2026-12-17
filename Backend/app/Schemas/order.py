# app/Schemas/order.py
from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

# In the order they happen.
PaymentStatus = Literal["pending_invoice", "invoiced", "deposit_paid", "paid"]
ShippingStatus = Literal["pending", "booked", "loaded", "departed", "arrived", "customs_clearance", "delivered"]


class OrderFulfillmentDetailInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    consignee_name: str = Field(min_length=1, max_length=255)
    consignee_phone: str = Field(min_length=1, max_length=50)
    shipping_address_line1: str = Field(min_length=1, max_length=255)
    shipping_address_line2: Optional[str] = Field(default=None, max_length=255)
    shipping_city: str = Field(min_length=1, max_length=120)
    shipping_state_province: Optional[str] = Field(default=None, max_length=120)
    shipping_postal_code: Optional[str] = Field(default=None, max_length=32)


class OrderFulfillmentDetailResponse(OrderFulfillmentDetailInput):
    model_config = ConfigDict(from_attributes=True)

    id: int
    identity_document_type: Optional[str] = None
    identity_document_url: Optional[str] = None
    identity_verified_at: Optional[datetime] = None


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quote_request_id: Optional[int] = None
    sourcing_request_id: Optional[int] = None
    unit_id: int
    user_id: Optional[int] = None
    contact_name: str
    contact_email: str
    final_price_usd: float
    incoterm: str
    destination_country: str
    destination_name: Optional[str] = None
    invoice_number: Optional[str] = None
    payment_status: str
    shipping_status: str
    shipping_status_updated_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    created_at: datetime
    unit_make: Optional[str] = None
    unit_model: Optional[str] = None
    unit_year: Optional[int] = None
    # Filled in only when one order is read, not in lists.
    fulfillment_details: Optional[OrderFulfillmentDetailResponse] = None


class StaffOrderResponse(OrderResponse):
    contact_whatsapp: Optional[str] = None
    unit_slug: str
    unit_status: str
    cancel_reason: Optional[str] = None
    # Another buyer has paid for this unit.
    unit_taken: bool = False


class StaffOrderList(BaseModel):
    items: List[StaffOrderResponse]
    next_cursor: Optional[int] = None
    counts: dict[str, int]


class _OrderChange(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class OrderShippingStatusUpdate(_OrderChange):
    shipping_status: ShippingStatus
    expected_status: ShippingStatus


class OrderPaymentStatusUpdate(_OrderChange):
    payment_status: PaymentStatus
    expected_status: PaymentStatus
    invoice_number: Optional[str] = Field(default=None, max_length=50)


class OrderCancel(_OrderChange):
    reason: str = Field(min_length=1, max_length=500)


class OrderCreateFromQuote(_OrderChange):
    quote_request_id: int
    final_price_usd: float = Field(gt=0, le=10_000_000)

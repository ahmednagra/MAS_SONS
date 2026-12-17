# app/Schemas/reference.py
from typing import Annotated, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Kind = Literal["make", "model", "body_type", "fuel_type", "drivetrain", "port"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class TermResponse(BaseModel):
    """What a form needs to offer the name. Public: it says nothing about stock."""
    model_config = ConfigDict(from_attributes=True)

    kind: Kind
    label_en: str
    label_ja: Optional[str] = None
    category: Optional[Literal["vehicle", "equipment"]] = None


class StaffTermResponse(TermResponse):
    id: int
    other_names: List[str] = []
    units: int = Field(default=0, description="Units that use it, whatever their status")


class TermUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label_ja: Optional[Name] = None
    category: Optional[Literal["vehicle", "equipment"]] = None
    other_names: List[Name] = Field(default=[], max_length=30)


class TermCreate(TermUpdate):
    kind: Kind
    label_en: Name

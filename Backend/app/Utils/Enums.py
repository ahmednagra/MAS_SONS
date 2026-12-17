# app/Utils/Enums.py
# StrEnum classes matching the CHECK constraints in the models.
from enum import StrEnum


class UnitStatus(StrEnum):
    """One lifecycle from first seller contact to sale (docs/decisions/0001, Decision 1)."""

    OFFERED = "offered"          # a seller has approached us; not yet valued
    VALUED = "valued"            # we have given the seller a number
    DECLINED = "declined"        # final: we passed, or the seller refused
    PURCHASED = "purchased"      # bought, not yet collected
    DRAFT = "draft"              # in the yard, being prepared and photographed
    AVAILABLE = "available"      # published
    RESERVED = "reserved"        # published, committed to a buyer
    SOLD = "sold"                # final
    UNAVAILABLE = "unavailable"  # temporarily withdrawn
    ARCHIVED = "archived"        # final


# The only statuses a buyer may ever see. Everything else is staff-only.
PUBLIC_UNIT_STATUSES: tuple[UnitStatus, ...] = (UnitStatus.AVAILABLE, UnitStatus.RESERVED)

# Allowed moves. A status with no entries is final.
UNIT_STATUS_TRANSITIONS: dict[UnitStatus, tuple[UnitStatus, ...]] = {
    UnitStatus.OFFERED: (UnitStatus.VALUED, UnitStatus.DECLINED),
    UnitStatus.VALUED: (UnitStatus.PURCHASED, UnitStatus.DECLINED),
    UnitStatus.DECLINED: (),
    UnitStatus.PURCHASED: (UnitStatus.DRAFT, UnitStatus.ARCHIVED),
    UnitStatus.DRAFT: (UnitStatus.AVAILABLE, UnitStatus.ARCHIVED),
    UnitStatus.AVAILABLE: (UnitStatus.RESERVED, UnitStatus.SOLD, UnitStatus.UNAVAILABLE),
    UnitStatus.RESERVED: (UnitStatus.SOLD, UnitStatus.AVAILABLE, UnitStatus.UNAVAILABLE),
    UnitStatus.SOLD: (),
    UnitStatus.UNAVAILABLE: (UnitStatus.AVAILABLE, UnitStatus.DRAFT, UnitStatus.ARCHIVED),
    UnitStatus.ARCHIVED: (),
}

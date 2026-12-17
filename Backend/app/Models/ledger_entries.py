# app/Models/ledger_entries.py
# ledger_entries — the dealer ledger (古物台帳) required by the Secondhand Articles Dealer Act, Art. 16 and 18.
from sqlalchemy import Column, BigInteger, Date, Integer, SmallInteger, Text, TIMESTAMP, ForeignKey, CheckConstraint, Index, func, text

from app.Models.base import Base


class LedgerEntry(Base):
    """A copy of the facts on the day, never edited: a database trigger blocks UPDATE and DELETE (migration 0003).
    A mistake is fixed by adding an entry that points at the wrong one."""

    __tablename__ = "ledger_entries"

    id = Column(BigInteger, primary_key=True)
    unit_id = Column(BigInteger, ForeignKey("units.id"), nullable=False)
    entry_type = Column(Text, nullable=False)
    transaction_date = Column(Date, nullable=False)
    item_type = Column(Text, nullable=False)  # 品目
    quantity = Column(Integer, nullable=False, server_default=text("1"))
    features = Column(Text, nullable=False)  # 特徴
    # The seller. Empty on a sale: buyers of cars are exempt (Enforcement Regulation Art. 18-2).
    party_name = Column(Text)
    party_address = Column(Text)
    party_occupation = Column(Text)
    party_age = Column(SmallInteger)
    identity_method = Column(Text)
    price_jpy = Column(BigInteger)
    corrects_entry_id = Column(BigInteger, ForeignKey("ledger_entries.id"))
    correction_reason = Column(Text)
    created_by = Column(BigInteger, ForeignKey("users.id"))
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("entry_type IN ('purchase','sale')", name="ck_ledger_entries_type"),
        CheckConstraint(
            "entry_type = 'sale' OR num_nulls(party_name, party_address, party_occupation, identity_method, price_jpy) = 0",
            name="ck_ledger_entries_purchase_complete",
        ),
        CheckConstraint(
            "(corrects_entry_id IS NULL) = (correction_reason IS NULL)", name="ck_ledger_entries_correction_reason"
        ),
        Index("idx_ledger_entries_date", "transaction_date", "id"),
        Index("idx_ledger_entries_unit", "unit_id"),
        Index("uq_ledger_entries_corrects", "corrects_entry_id", unique=True, postgresql_where=corrects_entry_id.isnot(None)),
    )

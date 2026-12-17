# app/Services/LedgerService.py
# The dealer ledger (古物台帳): entries are written by status changes, never typed in, and never edited.
import csv
import io
from datetime import date
from typing import Iterator, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.Models import LedgerEntry, Unit, UnitTrade, User
from app.Schemas.buying import LedgerCorrection, LedgerEntryResponse, LedgerListResponse
from app.Utils.Query import keyset_page

ITEM_TYPE = {"vehicle": "自動車", "equipment": "機械工具類"}
ENTRY_TYPE_JA = {"purchase": "受入（買受け）", "sale": "払出（売却）"}
IDENTITY_JA = {
    "drivers_license": "運転免許証", "my_number_card": "マイナンバーカード", "residence_card": "在留カード",
    "other_document": "その他の身分証明書", "signed_statement": "署名文書の受領", "third_party_inquiry": "第三者への照会",
}
CSV_HEADER = [
    "番号", "取引年月日", "受払区分", "品目", "数量", "特徴", "氏名・名称", "住所", "職業", "年齢", "確認方法",
    "代価（円）", "訂正元番号", "訂正理由", "訂正後番号",
]
_COPIED = (
    "unit_id", "entry_type", "transaction_date", "item_type", "quantity", "features", "party_name", "party_address",
    "party_occupation", "party_age", "identity_method", "price_jpy",
)


def age_on(born: Optional[date], day: date) -> Optional[int]:
    if born is None:
        return None
    return day.year - born.year - ((day.month, day.day) < (born.month, born.day))


def _features(unit: Unit) -> str:
    parts = [unit.make, unit.model, f"{unit.year}年式" if unit.year else None,
             f"車台・製造番号 {unit.chassis_number}" if unit.chassis_number else None, unit.color]
    return " / ".join(p for p in parts if p)


def _csv_safe(value: object) -> object:
    """Spreadsheets run text that starts like a formula; a leading quote keeps it as text."""
    return f"'{value}" if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


class LedgerService:
    @staticmethod
    def record_purchase(unit: Unit, trade: UnitTrade, staff: User, db: Session) -> None:
        party = trade.party
        name = f"{party.name}（担当: {party.contact_name}）" if party.kind == "company" else party.name
        db.add(LedgerEntry(
            unit_id=unit.id, entry_type="purchase", transaction_date=trade.purchased_on,
            item_type=ITEM_TYPE[unit.category], features=_features(unit),
            party_name=name, party_address=party.address, party_occupation=party.occupation,
            party_age=age_on(party.date_of_birth, trade.purchased_on), identity_method=trade.identity_method,
            price_jpy=trade.purchase_price_jpy, created_by=staff.id,
        ))

    @staticmethod
    def record_sale(unit: Unit, trade: Optional[UnitTrade], sold_on: date, staff: User, db: Session) -> None:
        """Required for cars, harmless for machinery. The buyer's details are not needed for either."""
        db.add(LedgerEntry(
            unit_id=unit.id, entry_type="sale", transaction_date=sold_on, item_type=ITEM_TYPE[unit.category],
            features=_features(unit), price_jpy=trade.sale_price_jpy if trade else None, created_by=staff.id,
        ))

    @staticmethod
    def _between(start: Optional[date], end: Optional[date]):
        stmt = select(LedgerEntry)
        if start:
            stmt = stmt.where(LedgerEntry.transaction_date >= start)
        if end:
            stmt = stmt.where(LedgerEntry.transaction_date <= end)
        return stmt

    @staticmethod
    def _corrected_by(ids: list[int], db: Session) -> dict[int, int]:
        if not ids:
            return {}
        return dict(db.execute(
            select(LedgerEntry.corrects_entry_id, LedgerEntry.id).where(LedgerEntry.corrects_entry_id.in_(ids))
        ).all())

    @staticmethod
    def _to_responses(rows: list[LedgerEntry], db: Session) -> list[LedgerEntryResponse]:
        corrected = LedgerService._corrected_by([r.id for r in rows], db)
        items = [LedgerEntryResponse.model_validate(r) for r in rows]
        for item in items:
            item.corrected_by_entry_id = corrected.get(item.id)
        return items

    @staticmethod
    def list_entries(
        start: Optional[date], end: Optional[date], unit_id: Optional[int], cursor: Optional[int], limit: int, db: Session,
    ) -> LedgerListResponse:
        stmt = LedgerService._between(start, end)
        if unit_id is not None:
            stmt = stmt.where(LedgerEntry.unit_id == unit_id)
        rows = db.execute(keyset_page(stmt, LedgerEntry.id, cursor, limit + 1)).scalars().all()
        page = list(rows[:limit])
        return LedgerListResponse(
            items=LedgerService._to_responses(page, db), next_cursor=page[-1].id if len(rows) > limit else None,
        )

    @staticmethod
    def correct(entry_id: int, data: LedgerCorrection, staff: User, db: Session) -> LedgerEntryResponse:
        """Add the right version and leave the wrong one visible. The caller commits."""
        wrong = db.execute(select(LedgerEntry).where(LedgerEntry.id == entry_id)).scalar_one_or_none()
        if wrong is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ledger entry not found")
        # The unit lock makes two people correcting the same entry queue up, so the second gets this message.
        db.execute(select(Unit.id).where(Unit.id == wrong.unit_id).with_for_update())
        if LedgerService._corrected_by([wrong.id], db):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="This entry was already corrected. Correct the newer entry instead.",
            )
        changes = {k: v for k, v in data.model_dump(exclude_unset=True, exclude={"reason"}).items() if v is not None}
        values = {f: getattr(wrong, f) for f in _COPIED}
        if all(values[k] == v for k, v in changes.items()):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Nothing is different from the entry.")
        row = LedgerEntry(**{**values, **changes}, corrects_entry_id=wrong.id, correction_reason=data.reason, created_by=staff.id)
        db.add(row)
        trade = db.execute(select(UnitTrade).where(UnitTrade.unit_id == wrong.unit_id)).scalar_one_or_none()
        if trade is not None and wrong.entry_type == "purchase":
            trade.purchase_price_jpy, trade.purchased_on, trade.identity_method = row.price_jpy, row.transaction_date, row.identity_method
        elif trade is not None:
            trade.sale_price_jpy = row.price_jpy
        db.flush()
        return LedgerService._to_responses([row], db)[0]

    @staticmethod
    def csv_rows(start: Optional[date], end: Optional[date], db: Session) -> Iterator[str]:
        """The ledger in transaction order, streamed in batches so its size never matters."""
        buffer = io.StringIO()
        writer = csv.writer(buffer)

        def flush() -> str:
            text = buffer.getvalue()
            buffer.seek(0)
            buffer.truncate()
            return text

        buffer.write("﻿")  # lets Excel read the Japanese correctly
        writer.writerow(CSV_HEADER)
        yield flush()
        stmt = LedgerService._between(start, end).order_by(LedgerEntry.transaction_date, LedgerEntry.id)
        for rows in db.execute(stmt.execution_options(yield_per=500)).scalars().partitions():
            corrected = LedgerService._corrected_by([r.id for r in rows], db)
            for r in rows:
                writer.writerow([_csv_safe(v) for v in (
                    r.id, r.transaction_date.isoformat(), ENTRY_TYPE_JA[r.entry_type], r.item_type, r.quantity, r.features,
                    r.party_name, r.party_address, r.party_occupation, r.party_age,
                    IDENTITY_JA.get(r.identity_method or "", ""), r.price_jpy, r.corrects_entry_id, r.correction_reason,
                    corrected.get(r.id),
                )])
            yield flush()

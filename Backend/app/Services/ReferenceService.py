# app/Services/ReferenceService.py
# The bilingual names: turning whatever someone typed into the one name we store, and staff edits to the list.
from typing import Any, Iterable, Optional, Sequence

from fastapi import HTTPException, status
from sqlalchemy import and_, exists, func, or_, select, tuple_, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.Models import ReferenceName, ReferenceTerm, Unit
from app.Schemas.reference import StaffTermResponse, TermCreate, TermResponse, TermUpdate
from app.Utils.catalog_normalize import has_japanese, name_key

# The unit column each kind fills. A model only has to be in English letters; the others must be on the list to publish.
COLUMNS = {
    "make": Unit.make, "model": Unit.model, "body_type": Unit.body_type, "fuel_type": Unit.fuel_type,
    "drivetrain": Unit.drivetrain, "port": Unit.port,
}
LISTED = {"make": "make", "body_type": "body type", "fuel_type": "fuel", "drivetrain": "drivetrain", "port": "port"}
# Typed freely and shown to buyers, whose site has no Japanese on it.
FREE_TEXT = {"model": "model", "engine": "engine", "transmission": "transmission", "color": "colour", "description": "description"}


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


class ReferenceService:
    # ---------------------------------------------------------------- reading
    @staticmethod
    def list_public(db: Session) -> list[TermResponse]:
        rows = db.execute(select(ReferenceTerm).order_by(ReferenceTerm.kind, func.lower(ReferenceTerm.label_en))).scalars()
        return [TermResponse.model_validate(r) for r in rows]

    @staticmethod
    def list_for_staff(kind: str, db: Session) -> list[StaffTermResponse]:
        rows = db.execute(
            select(ReferenceTerm).where(ReferenceTerm.kind == kind).options(selectinload(ReferenceTerm.names))
            .order_by(func.lower(ReferenceTerm.label_en))
        ).scalars().all()
        column = COLUMNS[kind]
        counts = dict(db.execute(
            select(column, func.count()).where(Unit.deleted_at.is_(None), column.isnot(None)).group_by(column)
        ).all())
        return [ReferenceService._to_staff(r, counts.get(r.label_en, 0)) for r in rows]

    @staticmethod
    def _to_staff(term: ReferenceTerm, units: int) -> StaffTermResponse:
        labels = {name_key(v) for v in (term.label_en, term.label_ja) if v}
        return StaffTermResponse(
            id=term.id, kind=term.kind, label_en=term.label_en, label_ja=term.label_ja, category=term.category, units=units,
            other_names=sorted(n.name for n in term.names if n.key not in labels),
        )

    # ------------------------------------------------------------ translating
    @staticmethod
    def translate_many(rows: Iterable[dict[str, Any]], db: Session) -> list[dict[str, Any]]:
        """Copies of unit fields with every known name in its listed English spelling. Unknown names stay as typed."""
        rows = [
            {k: " ".join(v.split()) if k in COLUMNS and isinstance(v, str) else v for k, v in row.items()} for row in rows
        ]
        wanted = {(k, name_key(row[k])) for row in rows for k in COLUMNS if row.get(k)}
        if not wanted:
            return rows
        found = {
            (kind, key): label for kind, key, label in db.execute(
                select(ReferenceName.kind, ReferenceName.key, ReferenceTerm.label_en)
                .join(ReferenceName.term).where(tuple_(ReferenceName.kind, ReferenceName.key).in_(wanted))
            )
        }
        return [
            {k: found.get((k, name_key(v)), v) if k in COLUMNS and v else v for k, v in row.items()} for row in rows
        ]

    @staticmethod
    def translate(fields: dict[str, Any], db: Session) -> dict[str, Any]:
        return ReferenceService.translate_many([fields], db)[0]

    @staticmethod
    def unlisted(unit: Any, db: Session) -> list[str]:
        """What has to change before buyers may see these names, in words."""
        used = {(kind, getattr(unit, kind)) for kind in LISTED if getattr(unit, kind)}
        listed = set(db.execute(
            select(ReferenceTerm.kind, ReferenceTerm.label_en).where(tuple_(ReferenceTerm.kind, ReferenceTerm.label_en).in_(used))
        ).tuples()) if used else set()
        problems = [f"{label} from the list of names" for kind, label in LISTED.items() if (kind, getattr(unit, kind)) in used - listed]
        return problems + [f"{label} in English" for field, label in FREE_TEXT.items() if has_japanese(getattr(unit, field))]

    @staticmethod
    def matches(keyword: str):
        """SQL condition: the unit's make, type or model is called this in either language. ユンボ finds excavators."""
        def named(kind: str):
            return select(ReferenceTerm.label_en).join(ReferenceTerm.names).where(
                ReferenceName.kind == kind, ReferenceName.key == name_key(keyword))

        return or_(
            Unit.make.in_(named("make")), Unit.body_type.in_(named("body_type")),
            exists(named("model").where(func.starts_with(func.lower(Unit.model), func.lower(ReferenceTerm.label_en)))),
        )

    # ---------------------------------------------------------------- editing
    @staticmethod
    def create(data: TermCreate, db: Session) -> tuple[StaffTermResponse, dict[str, Any]]:
        """Returns the term and what to write in the audit log. The caller commits."""
        if has_japanese(data.label_en) or not name_key(data.label_en):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Write the English name in English letters.")
        term = ReferenceTerm(kind=data.kind, label_en=" ".join(data.label_en.split()))
        return ReferenceService._save(term, data, db)

    @staticmethod
    def update(id: int, data: TermUpdate, db: Session) -> tuple[StaffTermResponse, dict[str, Any]]:
        return ReferenceService._save(ReferenceService._locked(id, db), data, db)

    @staticmethod
    def delete(id: int, db: Session) -> ReferenceTerm:
        term = ReferenceService._locked(id, db)
        if ReferenceService._count(term, db):
            raise _conflict(f"{term.label_en} is used by units in stock or in your records, so it can't be deleted.")
        db.delete(term)
        db.flush()
        return term

    @staticmethod
    def _locked(id: int, db: Session) -> ReferenceTerm:
        term = db.execute(select(ReferenceTerm).where(ReferenceTerm.id == id).with_for_update()).scalar_one_or_none()
        if term is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="This name no longer exists. Reload the page.")
        return term

    @staticmethod
    def _count(term: ReferenceTerm, db: Session) -> int:
        return db.execute(
            select(func.count()).select_from(Unit).where(COLUMNS[term.kind] == term.label_en, Unit.deleted_at.is_(None))
        ).scalar_one()

    @staticmethod
    def _save(term: ReferenceTerm, data: TermUpdate, db: Session) -> tuple[StaffTermResponse, dict[str, Any]]:
        term.label_ja, term.category = data.label_ja, data.category
        names = {name_key(n): n for n in reversed([term.label_en, *([data.label_ja] if data.label_ja else []), *data.other_names])}
        names.pop("", None)
        taken = db.execute(
            select(ReferenceName.name, ReferenceTerm.label_en).join(ReferenceName.term).where(
                ReferenceName.kind == term.kind, ReferenceName.key.in_(names), ReferenceName.term_id != (term.id or 0))
        ).first()
        if taken:
            raise _conflict(f"“{taken[0]}” already belongs to {taken[1]}.")
        db.add(term)
        kept = {n.key: n for n in term.names}
        for key, row in kept.items():
            if key not in names:
                term.names.remove(row)
        for key, name in names.items():
            if key in kept:
                kept[key].name = name
            else:
                term.names.append(ReferenceName(kind=term.kind, key=key, name=name))
        try:
            db.flush()
        except IntegrityError:
            raise _conflict("Someone else has just added one of these names. Reload the page and try again.")
        ReferenceService._adopt(term, names, db)
        changed = {"kind": term.kind, "label_en": term.label_en, "label_ja": term.label_ja, "category": term.category,
                   "names": sorted(names.values())}
        return ReferenceService._to_staff(term, ReferenceService._count(term, db)), changed

    @staticmethod
    def _adopt(term: ReferenceTerm, names: Sequence[str], db: Session) -> None:
        """Units that were waiting for this name get it now, so nobody has to open and correct each one."""
        column = COLUMNS[term.kind]
        listed = select(ReferenceTerm.label_en).where(ReferenceTerm.kind == term.kind)
        waiting = db.execute(select(column).distinct().where(and_(column.isnot(None), column.notin_(listed)))).scalars().all()
        spellings = [v for v in waiting if name_key(v) in names]
        if spellings:
            db.execute(update(Unit).where(column.in_(spellings)).values({column: term.label_en}))

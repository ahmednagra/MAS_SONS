# Bilingual names: whatever people type ends up as one listed English name, and staff can extend the list.
import pytest
from fastapi import HTTPException
from sqlalchemy import func, select

from app.Controllers.ReferenceController import ReferenceController
from app.Models import AuditLog, ReferenceName, ReferenceTerm, Unit
from app.Schemas.buying import UnitIntake
from app.Schemas.reference import TermCreate, TermUpdate
from app.Schemas.stock import StockSearchParams, UnitDetailsUpdate
from app.Services.BuyingService import BuyingService
from app.Services.ReferenceService import ReferenceService
from app.Services.StockService import StockService
from app.Services.UnitDetailsService import UnitDetailsService
from app.Utils.catalog_normalize import name_key
from tests.stock.helpers import make_unit, make_user


@pytest.fixture
def staff(db):
    user = make_user(db)
    db.commit()  # a refused change rolls back, and must not take the user with it
    return user


def _refused(code, says=""):
    return pytest.raises(HTTPException, check=lambda e: e.status_code == code and says in e.detail)


@pytest.mark.parametrize("kind, typed, stored", [
    ("make", "コマツ", "Komatsu"), ("make", "ｺﾏﾂ", "Komatsu"), ("make", "KOMATSU", "Komatsu"), ("make", "小松製作所", "Komatsu"),
    ("make", "  land   rover ", "Land Rover"), ("make", "CHEVROLET", "Chevrolet"), ("make", "メルセデスベンツ", "Mercedes-Benz"),
    ("make", "Nobody  Heard", "Nobody Heard"), ("model", "ﾊｲｴｰｽ", "Hiace"), ("model", "PC200-8", "PC200-8"),
    ("body_type", "ユンボ", "Excavator"), ("body_type", "バックホウ", "Excavator"), ("body_type", "タイヤショベル", "Wheel Loader"),
    ("body_type", "SUV / Crossover", "SUV"), ("body_type", "Vans", "Van"), ("body_type", "軽トラ", "Kei Truck"),
    ("fuel_type", "軽油", "Diesel"), ("fuel_type", "Diesel/BioDiesel", "Diesel"), ("drivetrain", "四駆", "4WD"), ("port", "横浜港", "Yokohama"),
])
def test_typed_names_become_the_listed_one(db, kind, typed, stored):
    once = ReferenceService.translate({kind: typed, "color": "白", "year": 2012}, db)
    assert once == {kind: stored, "color": "白", "year": 2012}
    assert ReferenceService.translate(once, db) == once


def test_stored_keys_match_the_code(db):
    """name_key() and the migration's copy of it must agree, or lookups silently miss."""
    for name, key in db.execute(select(ReferenceName.name, ReferenceName.key)).all():
        assert key == name_key(name)


def test_every_label_finds_its_own_term(db):
    for term in db.execute(select(ReferenceTerm)).scalars():
        for label in filter(None, (term.label_en, term.label_ja)):
            assert ReferenceService.translate({term.kind: label}, db) == {term.kind: term.label_en}


def test_japanese_enquiry_arrives_in_english(db):
    unit = BuyingService.intake(UnitIntake(category="vehicle", make="トヨタ", model="ハイエース", already_owned=True), db)
    assert (unit.make, unit.model) == ("Toyota", "Hiace")
    assert unit.slug.startswith("toyota-hiace-")


@pytest.mark.parametrize("keyword", ["ユンボ", "油圧ショベル", "excavator", "コマツ"])
def test_search_understands_both_languages(db, keyword):
    unit = make_unit(db, "available", make="Komatsu", category="equipment", body_type="Excavator", description="probe")
    make_unit(db, "available")
    found = StockService.search(StockSearchParams(keyword=keyword), db).items
    assert [u.id for u in found] == [unit.id]
    assert StockService.facets(db, StockSearchParams(keyword=keyword)).total == 1


def test_search_by_japanese_model_finds_its_versions(db):
    unit = make_unit(db, "available", model="Hiace Super GL")
    assert [u.id for u in StockService.search(StockSearchParams(keyword="ハイエース"), db).items] == [unit.id]


def test_published_names_must_be_listed(db):
    shown = make_unit(db, "available")
    with _refused(409, "make from the list of names"):
        UnitDetailsService.update(shown.id, UnitDetailsUpdate(make="Nobody Heard"), db)
    draft = make_unit(db, "draft", make="Nobody Heard", fuel_type="steam", drivetrain=None)
    assert UnitDetailsService.missing_to_publish(draft, db) == ["make from the list of names", "fuel from the list of names"]


def test_adding_a_name_updates_the_units_waiting_for_it(db, staff):
    waiting = [make_unit(db, "offered", make=m) for m in ("架空重機", "ｶｸｳ", "Kakuu")]
    other = make_unit(db, "draft", make="Nobody Heard")
    term = ReferenceController.create(
        TermCreate(kind="make", label_en="Kakuu", label_ja="架空重機", category="equipment", other_names=["カクウ"]), staff, db)
    assert (term.units, term.other_names) == (3, ["カクウ"])
    db.expire_all()
    assert {u.make for u in waiting} == {"Kakuu"} and other.make == "Nobody Heard"
    entry = db.execute(select(AuditLog).where(AuditLog.entity_type == "reference_term", AuditLog.entity_id == term.id)).scalar_one()
    assert (entry.action, entry.actor_user_id) == ("create", staff.id)


def test_one_name_cannot_mean_two_things(db, staff):
    with _refused(409, "belongs to Komatsu"):
        ReferenceController.create(TermCreate(kind="make", label_en="Kakuu", other_names=["ｺﾏﾂ"]), staff, db)
    with _refused(409, "belongs to Komatsu"):
        ReferenceController.create(TermCreate(kind="make", label_en="KOMATSU"), staff, db)
    assert ReferenceController.create(TermCreate(kind="model", label_en="Komatsu"), staff, db).id  # another kind is fine


def test_editing_replaces_the_other_names_only(db, staff):
    made = ReferenceController.create(TermCreate(kind="make", label_en="Kakuu", other_names=["カクウ"]), staff, db)
    edited = ReferenceController.update(made.id, TermUpdate(label_ja="架空", other_names=["架空重機", "架空"]), staff, db)
    assert (edited.label_en, edited.label_ja, edited.other_names) == ("Kakuu", "架空", ["架空重機"])
    assert ReferenceService.translate({"make": "カクウ"}, db) == {"make": "カクウ"}
    assert ReferenceService.translate({"make": "kakuu"}, db) == {"make": "Kakuu"}


def test_a_name_in_use_cannot_be_deleted(db, staff):
    made = ReferenceController.create(TermCreate(kind="make", label_en="Kakuu", other_names=["カクウ"]), staff, db)
    unit = make_unit(db, "sold", make="Kakuu")
    with _refused(409, "can't be deleted"):
        ReferenceController.delete(made.id, staff, db)
    unit.make = "Komatsu"
    db.flush()
    ReferenceController.delete(made.id, staff, db)
    assert db.execute(select(func.count()).select_from(ReferenceName).where(ReferenceName.term_id == made.id)).scalar_one() == 0


@pytest.mark.parametrize("name", ["架空", "---"])
def test_the_english_name_is_in_english(db, staff, name):
    with _refused(422):
        ReferenceController.create(TermCreate(kind="make", label_en=name), staff, db)


def test_only_buying_staff_change_names():
    from app.Utils.Helpers import require_buying_staff
    from routes.api.v0.admin.reference import router
    assert all(require_buying_staff in {d.call for d in r.dependant.dependencies} for r in router.routes)


def test_every_published_unit_uses_listed_names(db):
    for unit in db.execute(select(Unit).where(Unit.status.in_(("available", "reserved")), Unit.deleted_at.is_(None))).scalars():
        assert ReferenceService.unlisted(unit, db) == []

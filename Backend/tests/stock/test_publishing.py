# Getting a unit ready for buyers: its photos, its inspection sheet, and nothing claimed that staff didn't enter.
import re
import sys
from contextlib import nullcontext

import pytest
from fastapi import HTTPException

from app.Controllers.admin.AdminStockController import AdminStockController
from app.Models import Unit, UnitImage
from app.Schemas.buying import UnitIntake
from app.Schemas.stock import StockSearchParams, UnitDetailsUpdate, UnitPhotoOrder, UnitPhotoUpdate, UnitStatusUpdate
from app.Services.BuyingService import BuyingService
from app.Services.StockService import StockService
from app.Services.UnitStatusService import UnitStatusService
from app.Services.UploadService import MAX_PHOTOS_PER_UNIT, UploadService
from tests.stock.helpers import make_unit, make_user

module = sys.modules[UploadService.__module__]


class _Storage:
    def __init__(self):
        self.files = {}

    def url(self, key):
        return f"http://files.test/{key}"

    def key(self, url):
        return url.removeprefix("http://files.test/") if url.startswith("http://files.test/") else None

    def save(self, *, key, content, content_type):
        self.files[key] = content
        return self.url(key)

    def delete(self, key):
        self.files.pop(key, None)


@pytest.fixture
def storage(monkeypatch):
    fake = _Storage()
    monkeypatch.setattr(module, "get_storage_provider", lambda: fake)
    return fake


@pytest.fixture
def staff(db):
    return make_user(db, staff_role="sales")


def _add(db, unit, staff, n, photo_type="exterior"):
    return AdminStockController.add_photo(
        unit.id, content=b"\xff\xd8\xff" + bytes([n]) * 20, content_type="image/jpeg", photo_type=photo_type,
        sort_order=None, alt_text=None, staff=staff, db=db,
    )


def _shown(db, unit):
    db.expire_all()
    return [i.id for i in StockService.get_by_slug(unit.slug, db).images]


def _refused(code):
    return pytest.raises(HTTPException, check=lambda e: e.status_code == code)


def test_buyers_see_photos_in_the_order_staff_chose(db, storage, staff):
    unit = make_unit(db, "available")
    a, b, c = (_add(db, unit, staff, n).id for n in range(3))
    assert _shown(db, unit) == [a, b, c]
    AdminStockController.reorder_photos(unit.id, UnitPhotoOrder(image_ids=[c, a, b]), staff, db)
    assert _shown(db, unit) == [c, a, b]
    listed = StockService.search(StockSearchParams(make="Lifecycle Test"), db).items[0]
    assert listed.thumbnail_url == db.get(UnitImage, c).url


@pytest.mark.parametrize("pick", [lambda a, b: [a], lambda a, b: [a, b, b], lambda a, b: [a, b, 10**9]])
def test_order_must_name_every_photo_once(db, storage, staff, pick):
    unit = make_unit(db, "available")
    a, b = _add(db, unit, staff, 1).id, _add(db, unit, staff, 2).id
    with _refused(409):
        AdminStockController.reorder_photos(unit.id, UnitPhotoOrder(image_ids=pick(a, b)), staff, db)


def test_removed_photo_can_be_put_back_where_it_was(db, storage, staff):
    unit = make_unit(db, "available")
    a, b, c = (_add(db, unit, staff, n).id for n in range(3))
    AdminStockController.remove_photo(unit.id, b, staff, db)
    assert _shown(db, unit) == [a, c]
    AdminStockController.restore_photo(unit.id, b, staff, db)
    assert _shown(db, unit) == [a, b, c]
    with _refused(404):  # it's no longer removed
        AdminStockController.restore_photo(unit.id, b, staff, db)


def test_adding_the_same_photo_twice_keeps_one(db, storage, staff):
    unit = make_unit(db, "available")
    first, other = _add(db, unit, staff, 1), _add(db, unit, staff, 2)
    assert _add(db, unit, staff, 1).id == first.id
    AdminStockController.remove_photo(unit.id, first.id, staff, db)
    assert _add(db, unit, staff, 1).id == first.id
    assert _shown(db, unit) == [other.id, first.id]


def test_a_unit_holds_a_limited_number_of_photos(db, storage, staff):
    unit = make_unit(db, "draft")
    db.add_all(UnitImage(unit_id=unit.id, url=f"http://files.test/{i}", sort_order=i) for i in range(MAX_PHOTOS_PER_UNIT))
    db.flush()
    with _refused(409):
        _add(db, unit, staff, 1)
    assert storage.files == {}


def test_a_photo_is_only_reachable_through_its_own_unit(db, storage, staff):
    unit, other = make_unit(db, "draft"), make_unit(db, "draft")
    photo = _add(db, unit, staff, 1).id
    with _refused(404):
        AdminStockController.set_photo_type(other.id, photo, UnitPhotoUpdate(photo_type="interior"), staff, db)
    with _refused(404):
        AdminStockController.remove_photo(other.id, photo, staff, db)
    assert AdminStockController.set_photo_type(unit.id, photo, UnitPhotoUpdate(photo_type="odometer"), staff, db).photo_type == "odometer"


def test_a_replaced_or_removed_sheet_is_really_deleted(db, storage, staff):
    unit = make_unit(db, "draft")

    def put(body):
        return AdminStockController.set_auction_sheet(
            unit.id, content=b"%PDF-" + body, content_type="application/pdf", staff=staff, db=db).auction_sheet_url

    first = put(b"one")
    assert put(b"one") == first and len(storage.files) == 1
    assert put(b"two") != first and list(storage.files.values()) == [b"%PDF-two"]
    AdminStockController.remove_auction_sheet(unit.id, staff, db)
    assert storage.files == {}
    assert db.get(Unit, unit.id).auction_sheet_url is None


@pytest.mark.parametrize("over, says", [
    ({"repair_history": None}, "repair history"), ({"make": "架空重機"}, "make from the list of names"), ({"model": "ﾊｲｴｰｽ"}, "model in English"),
    ({"description": "程度良好です"}, "description in English"), ({"color": "白"}, "colour in English"),
    ({}, None), ({"repair_history": True}, None),
])
def test_publishing_needs_an_answer_on_repairs_and_english_names(db, staff, over, says):
    unit = make_unit(db, "draft", **over)
    missing = UnitStatusService.admin_detail(db, Unit.id == unit.id).missing_to_publish
    assert bool(missing) == bool(says)
    with pytest.raises(HTTPException, match=says) if says else nullcontext():
        UnitStatusService.change(unit.id, UnitStatusUpdate(status="available", expected_status="draft"), staff, db)
        db.flush()


def test_new_units_make_no_claim_about_repairs(db):
    unit = BuyingService.intake(UnitIntake(category="vehicle", make="Toyota", model="Hiace", already_owned=True), db)
    db.flush()
    db.refresh(unit)
    assert unit.repair_history is None


@pytest.mark.parametrize("make, words", [("コマツ", "komatsu"), ("架空重機", "unit")])
def test_english_name_gives_an_unpublished_unit_a_readable_address(db, staff, make, words):
    unit = BuyingService.intake(UnitIntake(category="equipment", make=make, model="ブルドーザー", already_owned=True), db)
    db.flush()
    old = unit.slug
    assert re.fullmatch(rf"{words}-[0-9a-f]{{8}}", old)
    AdminStockController.update_details(unit.id, UnitDetailsUpdate(make="Komatsu", model="D65"), staff, db)
    assert unit.slug == f"komatsu-d65-{old[-8:]}"
    AdminStockController.update_details(unit.id, UnitDetailsUpdate(model="D85"), staff, db)
    assert unit.slug == f"komatsu-d65-{old[-8:]}"  # links already shared keep working

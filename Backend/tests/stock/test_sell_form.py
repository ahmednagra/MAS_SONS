# tests/stock/test_sell_form.py
# The public /sell form: one enquiry makes one hidden, offered unit, and the open door can't be abused.
import sys
import uuid

import pytest
from fastapi import BackgroundTasks, HTTPException
from pydantic import ValidationError
from sqlalchemy import func, select

from app.Controllers.BuybackLeadController import BuybackLeadController
from app.Controllers.admin.AdminBuyingController import AdminBuyingController
from app.Models import BuybackLead, Notification, Party, Unit, UnitTrade
from app.Schemas.buyback_lead import BuybackLeadCreate, BuybackLeadReceipt
from app.Schemas.stock import StockSearchParams
from app.Services.BuybackLeadService import MAX_PER_PHONE_PER_DAY, MAX_PHOTOS, BuybackLeadService
from app.Services.Notifications.NotificationService import NotificationService
from app.Services.StockService import StockService
from tests.stock.helpers import make_trade, make_unit, make_user

module = sys.modules[BuybackLeadService.__module__]  # the package re-exports the class under the module's name
JPEG = ("image/jpeg", b"\xff\xd8\xff" + b"0" * 50)


class _Storage:
    def __init__(self, fail_on=None):
        self.files, self.fail_on = {}, fail_on

    def save(self, *, key, content, content_type):
        self.files[key] = content
        if len(self.files) == self.fail_on:
            raise OSError("disk full")
        return f"http://files.test/{key}"

    def delete(self, key):
        self.files.pop(key, None)


@pytest.fixture
def storage(monkeypatch):
    fake = _Storage()
    monkeypatch.setattr(module, "get_storage_provider", lambda: fake)
    return fake


def _form(**over) -> BuybackLeadCreate:
    return BuybackLeadCreate(**{**dict(
        submission_id=uuid.uuid4(), category="equipment", make="コマツ", model="PC200-8", year=2012, usage=8200,
        is_movable=True, location="茨城県つくば市", message="油圧に少し漏れがあります", name="鈴木 一郎", phone="090-5555-0001",
    ), **over})


def _send(db, data, photos=()):
    return BuybackLeadController.submit(data, list(photos), db, BackgroundTasks()).reference


def test_enquiry_becomes_a_hidden_offered_unit_with_everything_attached(db, storage):
    make_user(db)
    lead = db.get(BuybackLead, _send(db, _form(), [JPEG, JPEG]))
    unit = db.get(Unit, lead.unit_id)
    assert (unit.status, unit.category, unit.make, unit.year, unit.operating_hours, unit.mileage_km) == (
        "offered", "equipment", "Komatsu", 2012, 8200, None)
    trade = AdminBuyingController.get(unit.id, db)
    assert (trade.channel, trade.seller.name, trade.seller.phone) == ("web", "鈴木 一郎", "090-5555-0001")
    assert trade.enquiry.vehicle_or_equipment_description == "コマツ / PC200-8 / 2012年式 / 8,200時間\n油圧に少し漏れがあります"
    assert (trade.enquiry.location, trade.enquiry.is_movable, len(trade.enquiry.photos)) == ("茨城県つくば市", True, 2)
    assert StockService.search(StockSearchParams(make="コマツ"), db).items == []


def test_seller_photos_never_join_the_public_gallery(db, storage):
    unit_id = db.get(BuybackLead, _send(db, _form(), [JPEG])).unit_id
    assert StockService.get_for_staff(db, Unit.id == unit_id).images == []


def test_sending_twice_saves_once(db, storage):
    form = _form()
    assert _send(db, form, [JPEG]) == _send(db, form, [JPEG])
    assert len(storage.files) == 1
    assert db.execute(select(func.count()).where(BuybackLead.submission_id == form.submission_id)).scalar_one() == 1


def test_a_stranger_cannot_attach_to_a_known_seller(db, storage):
    """Typing a known seller's name and phone must not pull in their checked address and date of birth."""
    known = make_trade(db, make_unit(db, "offered")).party
    unit_id = db.get(BuybackLead, _send(db, _form(name=known.name, phone=known.phone))).unit_id
    party = db.execute(select(Party).join(UnitTrade).where(UnitTrade.unit_id == unit_id)).scalar_one()
    assert party.id != known.id and party.address is None and party.date_of_birth is None


def test_limits_per_phone_whatever_the_format(db, storage):
    for _ in range(MAX_PER_PHONE_PER_DAY):
        _send(db, _form())
    with pytest.raises(HTTPException) as exc:
        _send(db, _form(phone="０９０５５５５０００１"))
    assert exc.value.status_code == 429
    _send(db, _form(phone="090-5555-0002"))


def test_overall_limit(db, storage, monkeypatch):
    recent = db.execute(select(func.count(BuybackLead.id))).scalar_one()
    monkeypatch.setattr(module, "MAX_PER_HOUR", recent + 1)
    _send(db, _form(phone="090-5555-0003"))
    with pytest.raises(HTTPException) as exc:
        _send(db, _form(phone="090-5555-0004"))
    assert exc.value.status_code == 429


@pytest.mark.parametrize("photos", [
    [("image/jpeg", b"<script>")], [("image/svg+xml", b"<svg/>")], [("application/pdf", b"%PDF-1")], [JPEG] * (MAX_PHOTOS + 1)])
def test_bad_photos_save_nothing(db, storage, photos):
    form = _form()
    with pytest.raises(HTTPException) as exc:
        _send(db, form, photos)
    assert exc.value.status_code == 400 and storage.files == {}
    assert db.execute(select(BuybackLead).where(BuybackLead.submission_id == form.submission_id)).first() is None


def test_storage_failure_leaves_nothing_behind(db, monkeypatch):
    broken = _Storage(fail_on=2)
    monkeypatch.setattr(module, "get_storage_provider", lambda: broken)
    form, before = _form(), db.execute(select(func.count(Unit.id))).scalar_one()
    with pytest.raises(OSError):
        _send(db, form, [JPEG, JPEG])
    assert broken.files == {}
    assert db.execute(select(func.count(Unit.id))).scalar_one() == before
    assert db.execute(select(BuybackLead).where(BuybackLead.submission_id == form.submission_id)).first() is None


def test_notification_failure_does_not_lose_the_enquiry(db, storage, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("mail server down")
    monkeypatch.setattr(NotificationService, "notify_staff", boom)
    assert db.get(BuybackLead, _send(db, _form())) is not None


def test_staff_alert_names_the_unit_not_the_seller(db, storage):
    staff = make_user(db, staff_role="sales")
    _send(db, _form())
    alert = db.execute(select(Notification).where(Notification.recipient_id == staff.id)).scalar_one()
    text = f"{alert.title} {alert.body} {alert.action_url}"
    assert "PC200-8" in text and "/admin/stock/" in text
    assert "鈴木" not in text and "5555" not in text


@pytest.mark.parametrize("phone, ok", [
    ("０９０－１２３４－５６７８", True), ("+81 90 1234 5678", True), ("0296-48-6450", True), ("12345", False), ("call me", False), ("", False)])
def test_phone_numbers(phone, ok):
    if ok:
        assert _form(phone=phone).phone.isascii()
    else:
        with pytest.raises(ValidationError):
            _form(phone=phone)


def test_the_sender_learns_only_a_reference_number():
    assert set(BuybackLeadReceipt.model_fields) == {"reference"}
    with pytest.raises(ValidationError):
        _form(photo_urls=["https://evil.example/x.jpg"])


def test_enquiry_lists_are_for_buying_staff():
    from app.Utils.Helpers import require_buying_staff
    from routes.api.v0.admin.buyback_leads import router
    assert all(require_buying_staff in {d.call for d in r.dependant.dependencies} for r in router.routes)

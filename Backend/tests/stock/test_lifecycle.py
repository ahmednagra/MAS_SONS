# tests/stock/test_lifecycle.py
# Buyers see available and reserved units only, on every path; staff move units along allowed routes only.
# Everything runs in one outer transaction that is rolled back, so the database is left as it was.
import uuid

import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.Models import Unit, UnitStatusHistory, User
from app.Schemas.favorite import FavoriteCreate
from app.Schemas.quote_request import QuoteRequestCreate
from app.Schemas.order import OrderCreateFromQuote
from app.Schemas.stock import StockSearchParams, UnitStatusUpdate
from app.Services.FavoriteService import FavoriteService
from app.Services.OrderService import OrderService
from app.Services.QuoteRequestService import QuoteRequestService
from app.Services.StockService import StockService
from app.Services.UnitStatusService import UnitStatusService
from app.Utils.Enums import PUBLIC_UNIT_STATUSES, UNIT_STATUS_TRANSITIONS, UnitStatus

HIDDEN = [s for s in UnitStatus if s not in PUBLIC_UNIT_STATUSES]


@pytest.fixture
def db():
    try:
        from config.database import engine
        connection = engine.connect()
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"database unreachable: {exc}")
    outer = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint", autoflush=False)
    yield session
    session.close()
    outer.rollback()
    connection.close()


def _unit(db, status, make="Lifecycle Test") -> Unit:
    unit = Unit(
        slug=f"lifecycle-{uuid.uuid4().hex}", category="vehicle", body_type="Van", make=make, model="Probe",
        year=2020, price_usd=1000, port="Yokohama", auction_grade="4", chassis_number="TEST", description="probe",
        status=status,
    )
    db.add(unit)
    db.flush()
    return unit


def _user(db, user_type="staff") -> User:
    user = User(email=f"{uuid.uuid4().hex}@example.test", full_name="Test Person", user_type=user_type,
                staff_role="sales" if user_type == "staff" else None)
    db.add(user)
    db.flush()
    return user


def _quote(unit) -> QuoteRequestCreate:
    return QuoteRequestCreate(unit_id=unit.id, contact_name="B", contact_email="b@example.com",
                              destination_country="KE", incoterm="FOB")


def _status_of(exc) -> int:
    return exc.value.status_code


def test_every_status_has_rules():
    assert set(UNIT_STATUS_TRANSITIONS) == set(UnitStatus)


def test_new_units_are_hidden_until_published(db):
    unit = _unit(db, None)
    db.execute(Unit.__table__.update().where(Unit.id == unit.id).values(status=Unit.__table__.c.status.server_default.arg))
    db.refresh(unit)
    assert unit.status not in PUBLIC_UNIT_STATUSES


@pytest.mark.parametrize("status", HIDDEN)
def test_hidden_unit_is_absent_from_every_buyer_path(db, status):
    before = StockService.count(db).count
    unit, buyer = _unit(db, status), _user(db, "buyer")
    probe = StockSearchParams(make="Lifecycle Test")

    assert StockService.search(probe, db).items == []
    assert StockService.search(probe, db).total == 0
    assert StockService.facets(db, probe).total == 0
    assert "Lifecycle Test" not in {m.value for m in StockService.facets(db).makes}
    assert StockService.count(db).count == before
    assert StockService.get_by_ids([unit.id], db).items == []
    for call in (
        lambda: StockService.get_by_slug(unit.slug, db),
        lambda: StockService.insights(unit.slug, db),
        lambda: QuoteRequestService.create(_quote(unit), None, db),
        lambda: FavoriteService.add(buyer, FavoriteCreate(unit_id=unit.id), db),
    ):
        with pytest.raises(HTTPException) as exc:
            call()
        assert _status_of(exc) == 404


@pytest.mark.parametrize("status", HIDDEN)
def test_hidden_unit_never_appears_as_a_comparable(db, status):
    shown, hidden = _unit(db, "available"), _unit(db, status)
    insights = StockService.insights(shown.slug, db)
    assert hidden.id not in {u.id for u in insights.comparables} | {p.id for p in insights.price_points}


@pytest.mark.parametrize("status", PUBLIC_UNIT_STATUSES)
def test_published_unit_is_visible_and_quotable(db, status):
    unit = _unit(db, status)
    assert [u.id for u in StockService.search(StockSearchParams(make="Lifecycle Test"), db).items] == [unit.id]
    assert StockService.get_by_slug(unit.slug, db).status == status
    assert QuoteRequestService.create(_quote(unit), None, db).unit_id == unit.id


def test_staff_see_every_status_and_can_narrow(db):
    ids = {s: _unit(db, s).id for s in UnitStatus}
    probe = StockSearchParams(make="Lifecycle Test")
    assert {u.id for u in StockService.search(probe, db, statuses=None).items} == set(ids.values())
    assert [u.id for u in StockService.search(probe, db, statuses=[UnitStatus.DECLINED]).items] == [ids[UnitStatus.DECLINED]]


@pytest.mark.parametrize("current", list(UnitStatus))
@pytest.mark.parametrize("target", list(UnitStatus))
def test_only_allowed_moves_are_accepted(db, current, target):
    unit, staff = _unit(db, current), _user(db)
    move = UnitStatusUpdate(status=target, expected_status=current, note="  why  ")
    if target in UNIT_STATUS_TRANSITIONS[current]:
        UnitStatusService.change(unit.id, move, staff, db)
        db.flush()
        detail = UnitStatusService.admin_detail(db, Unit.id == unit.id)
        assert detail.status == target
        assert detail.next_statuses == list(UNIT_STATUS_TRANSITIONS[target])
        entry = detail.status_history[0]
        assert (entry.from_status, entry.to_status, entry.note, entry.changed_by_name) == (current, target, "why", "Test Person")
    else:
        with pytest.raises(HTTPException) as exc:
            UnitStatusService.change(unit.id, move, staff, db)
        assert _status_of(exc) == 409
        db.flush()
        assert db.execute(select(UnitStatusHistory).where(UnitStatusHistory.unit_id == unit.id)).first() is None


def test_stale_page_cannot_overwrite_a_newer_status(db):
    unit, staff = _unit(db, "reserved"), _user(db)
    with pytest.raises(HTTPException) as exc:
        UnitStatusService.change(unit.id, UnitStatusUpdate(status="sold", expected_status="available"), staff, db)
    assert _status_of(exc) == 409
    assert unit.status == "reserved"


def test_buyer_keeps_vehicle_name_on_their_order_after_it_is_sold(db):
    unit, buyer = _unit(db, "available"), _user(db, "buyer")
    quote = QuoteRequestService.create(_quote(unit), buyer, db)
    OrderService.create_from_quote(OrderCreateFromQuote(quote_request_id=quote.id, final_price_usd=900), db)
    unit.status = "sold"
    db.flush()
    order = OrderService.list_mine(buyer, None, 10, db)[0]
    assert (order.unit_make, order.unit_model, order.unit_year) == ("Lifecycle Test", "Probe", 2020)

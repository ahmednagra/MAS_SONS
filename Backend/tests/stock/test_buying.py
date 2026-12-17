# tests/stock/test_buying.py
# Buying records: what each step needs, what the ledger keeps, and who may see it.
from datetime import date, timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy import select, text, update
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.Controllers.admin.AdminBuyingController import AdminBuyingController
from app.Models import AuditLog, LedgerEntry, Party, Unit, UnitTrade
from app.Schemas import stock as stock_schemas
from app.Schemas.buying import CostCreate, LedgerCorrection, PartyInput, TradeUpdate, UnitIntake
from app.Schemas.stock import StockSearchParams, UnitDetailsUpdate, UnitStatusUpdate
from app.Services.BuyingService import BuyingService, today_jst
from app.Services.LedgerService import LedgerService, age_on
from app.Services.StockService import StockService
from app.Services.UnitDetailsService import REQUIRED_TO_PUBLISH, UnitDetailsService
from app.Services.UnitStatusService import UnitStatusService
from tests.stock.helpers import make_trade, make_unit, make_user


def _move(db, unit, staff, target, note=None):
    UnitStatusService.change(unit.id, UnitStatusUpdate(status=target, expected_status=unit.status, note=note), staff, db)
    db.flush()


def _entries(db, unit):
    return db.execute(select(LedgerEntry).where(LedgerEntry.unit_id == unit.id).order_by(LedgerEntry.id)).scalars().all()


def _refused(call, code, match=""):
    with pytest.raises(HTTPException, match=match) as exc:
        call()
    assert exc.value.status_code == code
    return exc.value.detail


def test_first_contact_to_sale(db):
    staff = make_user(db)
    created = AdminBuyingController.intake(UnitIntake(
        category="equipment", make="コマツ", model="PC200-8", seller_name="鈴木建設", seller_phone="03-1234-5678",
        channel="line", asking_price_jpy=3_000_000), staff, db)
    unit = db.get(Unit, created.id)
    assert unit.status == "offered" and unit.slug.startswith("komatsu-pc200-8-") and created.price_usd is None

    _refused(lambda: _move(db, unit, staff, "valued"), 409, "offer")
    BuyingService.update(unit.id, TradeUpdate(offer_price_jpy=2_000_000), db)
    db.flush()
    _move(db, unit, staff, "valued")

    detail = _refused(lambda: _move(db, unit, staff, "purchased"), 409, "ledger needs")
    for needed in ("purchase price", "purchase date", "identity", "address", "occupation", "serial number", "date of birth"):
        assert needed in detail
    assert _entries(db, unit) == [] and unit.status == "valued"

    UnitDetailsService.update(unit.id, UnitDetailsUpdate(chassis_number="PC200-123", year=2012), db)
    BuyingService.update(unit.id, TradeUpdate(
        purchase_price_jpy=1_900_000, purchased_on=date(2026, 12, 1), identity_method="other_document",
        seller=PartyInput(kind="company", contact_name="鈴木 一郎", address="東京都港区1-2-3", occupation="建設業")), db)
    db.flush()
    _move(db, unit, staff, "purchased")
    bought = _entries(db, unit)[0]
    assert (bought.entry_type, bought.item_type, bought.price_jpy, bought.transaction_date) == (
        "purchase", "機械工具類", 1_900_000, date(2026, 12, 1))
    assert bought.party_name == "鈴木建設（担当: 鈴木 一郎）" and "PC200-123" in bought.features

    _move(db, unit, staff, "draft")
    missing = _refused(lambda: _move(db, unit, staff, "available"), 409, "Buyers can't see")
    assert "price" in missing and "port" in missing and "serial" not in missing
    UnitDetailsService.update(unit.id, UnitDetailsUpdate(make="Komatsu", repair_history=False,
        body_type="Excavator", price_usd=21000, port="Yokohama", auction_grade="4", description="Runs well"), db)
    db.flush()
    _move(db, unit, staff, "available")

    AdminBuyingController.add_cost(unit.id, CostCreate(category="transport", amount_jpy=120_000, incurred_on=today_jst()), staff, db)
    result = AdminBuyingController.add_cost(unit.id, CostCreate(category="repair", amount_jpy=80_000, incurred_on=today_jst()), staff, db)
    assert (result.costs_total_jpy, result.total_cost_jpy, result.profit_jpy) == (200_000, 2_100_000, None)
    BuyingService.update(unit.id, TradeUpdate(sale_price_jpy=3_100_000), db)
    db.flush()
    _move(db, unit, staff, "sold")
    sale = _entries(db, unit)[1]
    assert (sale.entry_type, sale.party_name, sale.price_jpy, sale.transaction_date) == ("sale", None, 3_100_000, today_jst())
    assert BuyingService.get(unit.id, db).profit_jpy == 1_000_000
    left = AdminBuyingController.remove_cost(unit.id, result.costs[0].id, staff, db)
    assert left.costs_total_jpy in (80_000, 120_000) and left.profit_jpy == 3_100_000 - 1_900_000 - left.costs_total_jpy


@pytest.mark.parametrize("field", ["purchase_price_jpy", "purchased_on", "identity_method"])
def test_purchase_needs_every_trade_fact(db, field):
    unit, staff = make_unit(db, "valued"), make_user(db)
    make_trade(db, unit, **{field: None})
    _refused(lambda: _move(db, unit, staff, "purchased"), 409)
    assert _entries(db, unit) == []


@pytest.mark.parametrize("field", ["address", "occupation", "date_of_birth"])
def test_purchase_needs_every_seller_fact(db, field):
    unit, staff = make_unit(db, "valued"), make_user(db)
    setattr(make_trade(db, unit).party, field, None)
    db.flush()
    _refused(lambda: _move(db, unit, staff, "purchased"), 409)


def test_declining_needs_a_reason(db):
    unit, staff = make_unit(db, "offered"), make_user(db)
    _refused(lambda: _move(db, unit, staff, "declined", note="   "), 409, "why")
    _move(db, unit, staff, "declined", note="Frame damage")


def test_purchase_facts_are_locked_after_buying_but_the_rest_is_not(db):
    unit, staff = make_unit(db, "valued"), make_user(db)
    make_trade(db, unit)
    _move(db, unit, staff, "purchased")
    for change in (TradeUpdate(purchase_price_jpy=1), TradeUpdate(seller=PartyInput(address="x")), TradeUpdate(identity_method=None)):
        _refused(lambda: BuyingService.update(unit.id, change, db), 409, "ledger")
    assert BuyingService.update(unit.id, TradeUpdate(collected_on=date(2026, 6, 20)), db) == ["collected_on"]


def test_ledger_keeps_the_facts_of_the_day(db):
    unit, staff = make_unit(db, "valued"), make_user(db)
    trade = make_trade(db, unit)
    _move(db, unit, staff, "purchased")
    trade.party.address = "moved away"
    unit.chassis_number = "CHANGED"
    db.flush()
    entry = _entries(db, unit)[0]
    assert entry.party_address == "茨城県下妻市1-1" and "TEST-1" in entry.features
    assert entry.party_age == 45  # the day before turning 46


@pytest.mark.parametrize("statement", [
    "UPDATE ledger_entries SET price_jpy = 1", "DELETE FROM ledger_entries", "TRUNCATE ledger_entries CASCADE"])
def test_database_refuses_to_change_the_ledger(db, statement):
    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text(statement))


def test_correction_adds_an_entry_and_keeps_the_original(db):
    unit, staff = make_unit(db, "valued"), make_user(db)
    make_trade(db, unit)
    _move(db, unit, staff, "purchased")
    wrong = _entries(db, unit)[0]
    _refused(lambda: LedgerService.correct(wrong.id, LedgerCorrection(reason="typo", price_jpy=850_000), staff, db), 422)
    right = AdminBuyingController.correct_ledger(wrong.id, LedgerCorrection(reason="Typo in price", price_jpy=580_000), staff, db)
    assert (right.price_jpy, right.party_name, right.corrects_entry_id) == (580_000, "山田 太郎", wrong.id)
    newest, original = LedgerService.list_entries(None, None, unit.id, None, 10, db).items
    assert (original.price_jpy, original.corrected_by_entry_id, newest.id) == (850_000, right.id, right.id)
    assert BuyingService.get(unit.id, db).purchase_price_jpy == 580_000
    _refused(lambda: LedgerService.correct(wrong.id, LedgerCorrection(reason="again", price_jpy=1), staff, db), 409)


def test_export_is_excel_safe_and_in_date_order(db):
    staff = make_user(db)
    for day, name in ((date(1999, 2, 2), "=HYPERLINK(1)"), (date(1999, 1, 1), "佐藤")):
        unit = make_unit(db, "valued")
        make_trade(db, unit, purchased_on=day).party.name = name
        db.flush()
        _move(db, unit, staff, "purchased")
    lines = "".join(LedgerService.csv_rows(date(1999, 1, 1), date(1999, 12, 31), db)).splitlines()
    assert lines[0].startswith("﻿番号") and len(lines) == 3
    assert "佐藤" in lines[1] and "'=HYPERLINK(1)" in lines[2]


def test_same_seller_is_reused_only_on_name_and_phone(db):
    staff = make_user(db)

    def seller(name, phone):
        unit = AdminBuyingController.intake(UnitIntake(
            category="vehicle", make="toyota", model="Hiace", seller_name=name, seller_phone=phone), staff, db)
        return db.execute(select(UnitTrade.party_id).where(UnitTrade.unit_id == unit.id)).scalar_one()

    first = seller("田中", "090-9999-0001")
    assert seller("田中", "09099990001") == first
    assert seller("田中", "090-9999-0002") != first
    assert seller("中田", "090-9999-0001") != first
    assert seller("田中", None) != seller("田中", None)


def test_stock_we_already_own_starts_as_a_hidden_draft(db):
    _refused(lambda: BuyingService.intake(UnitIntake(category="vehicle", make="a", model="b"), db), 422)
    unit = BuyingService.intake(UnitIntake(category="vehicle", make="toyota", model="b", already_owned=True), db)
    assert (unit.status, unit.make) == ("draft", "Toyota")
    assert BuyingService.get(unit.id, db).seller is None


def test_sales_staff_can_take_a_call_but_not_value_buy_or_decline(db):
    sales = make_user(db, staff_role="sales")
    unit = make_unit(db, "offered")
    make_trade(db, unit)
    for target in ("valued", "declined"):
        _refused(lambda: _move(db, unit, sales, target, note="x"), 403)


@pytest.mark.parametrize("field", list(REQUIRED_TO_PUBLISH))
def test_published_units_are_always_complete(db, field):
    unit = make_unit(db, "available")
    _refused(lambda: UnitDetailsService.update(unit.id, UnitDetailsUpdate(**{field: None}), db), 409)
    with pytest.raises(IntegrityError):
        db.execute(update(Unit).where(Unit.id == unit.id).values({field: None}))


def test_future_dates_are_refused(db):
    unit, staff = make_unit(db, "valued"), make_user(db)
    tomorrow = today_jst() + timedelta(days=1)
    _refused(lambda: BuyingService.update(unit.id, TradeUpdate(purchased_on=tomorrow), db), 422)
    _refused(lambda: BuyingService.add_cost(unit.id, CostCreate(category="repair", amount_jpy=1, incurred_on=tomorrow), staff, db), 422)


def test_audit_log_never_holds_personal_data(db):
    unit, staff = make_unit(db, "offered"), make_user(db)
    AdminBuyingController.update(unit.id, TradeUpdate(seller=PartyInput(name="秘密 花子", address="秘密の住所")), staff, db)
    logged = db.execute(select(AuditLog.changed_fields).where(AuditLog.entity_id == unit.id)).scalars().all()
    assert logged == [{"buying_fields": ["seller.name", "seller.address"]}]


def test_buyer_responses_have_no_buying_fields():
    private = set(Party.__table__.c.keys()) | set(UnitTrade.__table__.c.keys())
    private -= {"id", "created_at", "updated_at"}
    for schema in (stock_schemas.UnitResponse, stock_schemas.UnitSummaryResponse, stock_schemas.UnitInsightsResponse):
        assert not private & set(schema.model_fields), schema


def test_incomplete_units_do_not_break_the_staff_list(db):
    make_unit(db, "offered", year=None, price_usd=None, body_type=None, port=None, auction_grade=None,
              chassis_number=None, description=None)
    page = StockService.search_for_staff(StockSearchParams(make="Lifecycle Test", sort="price_asc"), None, db)
    assert page.total == 1 and page.items[0].price_usd is None


@pytest.mark.parametrize("born, day, age", [
    (date(1980, 6, 15), date(2026, 6, 14), 45), (date(1980, 6, 15), date(2026, 6, 15), 46),
    (date(2000, 2, 29), date(2026, 2, 28), 25), (None, date(2026, 1, 1), None)])
def test_age(born, day, age):
    assert age_on(born, day) == age


def _guards(dependant) -> set:
    return {dependant.call}.union(*(_guards(d) for d in dependant.dependencies))


def test_every_buying_route_is_guarded():
    """Intake is open to all staff; any other route added to this router must be for buying staff."""
    from app.Utils.Helpers import require_buying_staff, require_staff
    from routes.api.v0.admin.buying import router

    open_to_staff = [r.path for r in router.routes if require_buying_staff not in _guards(r.dependant)]
    assert open_to_staff == ["/admin/stock"]
    assert all(require_staff in _guards(r.dependant) for r in router.routes)


@pytest.mark.parametrize("role, allowed", [("admin", True), ("stock_manager", True), ("sales", False), (None, False)])
def test_who_counts_as_buying_staff(db, role, allowed):
    from app.Utils.Helpers import require_buying_staff

    user = make_user(db, staff_role=role)
    if allowed:
        assert require_buying_staff(user) is user
    else:
        _refused(lambda: require_buying_staff(user), 403)

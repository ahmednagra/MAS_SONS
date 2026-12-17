# From a buyer's question to a delivered unit: what staff may do, what buyers are told, and never selling a unit twice.
import sys
from datetime import timedelta

import pytest
from fastapi import BackgroundTasks, HTTPException
from pydantic import ValidationError
from sqlalchemy import select

from app.Controllers.AuthController import AuthController
from app.Controllers.QuoteRequestController import QuoteRequestController
from app.Controllers.SourcingRequestController import SourcingRequestController
from app.Controllers.admin.AdminOrderController import AdminOrderController
from app.Models import Notification, Order, Unit, UnitStatusHistory
from app.Schemas.auth import MagicLinkRequest
from app.Schemas.order import (
    OrderCancel, OrderCreateFromQuote, OrderFulfillmentDetailInput, OrderPaymentStatusUpdate, OrderShippingStatusUpdate,
)
from app.Schemas.quote_request import QuoteItems, QuoteRequestClose, QuoteRequestCreate, QuoteRequestQuote
from app.Schemas.review import ReviewCreate
from app.Schemas.sourcing_request import SourcingOfferCreate, SourcingRequestCreate, SourcingRequestStatusUpdate
from app.Services.BuyingService import today_jst
from app.Services.Notifications.Email.TemplateRenderer import TemplateRenderer
from app.Services.Notifications.NotificationService import NotificationService
from app.Services.OrderService import OrderService
from app.Services.QuoteRequestService import QuoteRequestService
from app.Services.ReviewService import ReviewService
from config.settings import settings
from tests.stock.helpers import make_trade, make_unit, make_user


@pytest.fixture
def staff(db):  # noqa: F811
    user = make_user(db, staff_role="sales")
    db.commit()
    return user


@pytest.fixture
def buyer(db):  # noqa: F811
    user = make_user(db, "buyer")
    db.commit()
    return user


@pytest.fixture
def unit(db):  # noqa: F811
    row = make_unit(db, "available")
    make_trade(db, row)
    db.commit()
    return row


def _refused(code, says=""):
    return pytest.raises(HTTPException, check=lambda e: e.status_code == code and says in e.detail)


def _ask(db, unit, buyer=None, incoterm="CFR", email="buyer@example.com"):
    data = QuoteRequestCreate(unit_id=unit.id, contact_name="Asha Buyer", contact_email=email, contact_whatsapp="+254 700 000000",
                              destination_country="ke", incoterm=incoterm, notes="Is it clean?")
    return QuoteRequestController.create(data, buyer, db, BackgroundTasks())


def _answer(db, quote, staff, mail=None, **items):
    data = QuoteRequestQuote(items={**dict(unit=10_000, freight=1_450.5), **items}, message="Sails on 3 January.",
                             previous_quoted_at=quote.quoted_at)
    return QuoteRequestController.quote(quote.id, data, staff, db, mail or BackgroundTasks())


def _order(db, unit, staff, buyer=None, **kw):
    quote = _answer(db, _ask(db, unit, buyer, **kw), staff)
    return AdminOrderController.create_from_quote(OrderCreateFromQuote(quote_request_id=quote.id, final_price_usd=11_450.5), staff, db)


def _pay(db, order, staff, to, invoice=None, mail=None, expected=None):
    current = expected or db.get(Order, order.id).payment_status
    return AdminOrderController.update_payment_status(
        order.id, OrderPaymentStatusUpdate(payment_status=to, expected_status=current, invoice_number=invoice), staff, db,
        mail or BackgroundTasks())


def _ship(db, order, staff, to, mail=None, expected=None):
    current = expected or db.get(Order, order.id).shipping_status
    return AdminOrderController.update_shipping_status(
        order.id, OrderShippingStatusUpdate(shipping_status=to, expected_status=current), staff, db, mail or BackgroundTasks())


def _mails(background):
    """(template, context) of every email queued, rendered to prove no template needs something it isn't given."""
    sent = [(t.args[1], t.args[3]) for t in background.tasks]
    for template, context in sent:
        html, text = TemplateRenderer.render(template, context)
        assert html and text
    return sent


# ------------------------------------------------------------------ quotes
def test_a_question_reaches_staff_with_a_working_link(db, staff, unit):
    mail = BackgroundTasks()
    quote = QuoteRequestController.create(
        QuoteRequestCreate(unit_id=unit.id, contact_name="Asha", contact_email="a@example.com", destination_country="KE", incoterm="CIF"),
        None, db, mail)
    note = db.execute(select(Notification).where(Notification.recipient_id == staff.id)).scalar_one()
    assert note.action_url == f"/admin/quotes/{quote.id}"
    assert {m[0] for m in _mails(mail)} == {"quote_requests/confirmation", "quote_requests/staff_alert"}
    listed = QuoteRequestService.list_for_staff("pending", None, 10, db)
    assert listed.items[0].id == quote.id and listed.counts["pending"] >= 1
    assert (listed.items[0].destination_name, listed.items[0].unit_slug) == ("Kenya", unit.slug)


def test_the_answer_is_itemised_and_the_total_is_worked_out(db, staff, buyer, unit):
    mail = BackgroundTasks()
    quote = _answer(db, _ask(db, unit, buyer), staff, mail, documents=60)
    assert (quote.status, quote.quoted_price_usd, quote.quoted_by_name) == ("quoted", 11_510.5, "Test Person")
    assert quote.quote_valid_until == today_jst() + timedelta(days=7)
    [(template, context)] = _mails(mail)
    html, text = TemplateRenderer.render(template, context)
    for part in ("$10,000.00", "Ocean freight: $1,450.50", "Documents and courier: $60.00", "Total: $11,510.50", "C&F", "Kenya", "Sails on 3 January."):
        assert part in text
    assert "reply to this email" not in text  # nobody reads the sending address unless EMAIL_REPLY_TO is set
    mine = QuoteRequestService.list_mine(buyer, None, 10, db)[0]
    assert (mine.quote_items.freight, mine.quote_message) == (1_450.5, "Sails on 3 January.")
    assert not hasattr(mine, "close_reason") and not hasattr(mine, "quoted_by_name")


@pytest.mark.parametrize("incoterm, items, says", [
    ("FOB", dict(freight=100), "FOB doesn't include"), ("FOB", dict(freight=0, insurance=5), "FOB doesn't include"),
    ("CFR", dict(freight=0), "Enter the freight"), ("CFR", dict(insurance=80), "doesn't include insurance"),
    ("CIF", dict(), "Enter the insurance"), ("FOB", dict(freight=0), None), ("CIF", dict(insurance=80), None),
])
def test_a_quote_contains_what_its_price_term_promises(db, staff, unit, incoterm, items, says):
    quote = _ask(db, unit, incoterm=incoterm)
    if says:
        with _refused(422, says):
            _answer(db, quote, staff, **items)
    else:
        assert _answer(db, quote, staff, **items).status == "quoted"


def test_two_colleagues_cannot_both_answer(db, staff, unit):
    quote = _ask(db, unit)
    first = _answer(db, quote, staff)
    with _refused(409, "colleague"):
        _answer(db, quote, staff, unit=9_000)  # still looking at the unanswered page
    assert _answer(db, first, staff, unit=9_000).quoted_price_usd == 10_450.5  # a deliberate change is fine


def test_closing_needs_a_reason_and_can_be_undone(db, staff, unit):
    quote = _answer(db, _ask(db, unit), staff)
    with pytest.raises(ValidationError):
        QuoteRequestClose(closed=True)
    closed = QuoteRequestController.set_closed(quote.id, QuoteRequestClose(closed=True, reason="Too expensive"), staff, db)
    assert (closed.status, closed.close_reason) == ("closed", "Too expensive")
    with _refused(409, "closed"):
        _answer(db, closed, staff)
    assert QuoteRequestController.set_closed(quote.id, QuoteRequestClose(closed=False), staff, db).status == "quoted"


@pytest.mark.parametrize("bad", [dict(incoterm="EXW"), dict(destination_country="XX"), dict(contact_name=" "), dict(notes="x" * 2001)])
def test_bad_input_is_refused_and_never_crashes(db, unit, bad):
    good = dict(unit_id=unit.id, contact_name="A", contact_email="a@example.com", destination_country="KE", incoterm="FOB")
    with pytest.raises((ValidationError, HTTPException)):
        QuoteRequestService.create(QuoteRequestCreate(**{**good, **bad}), None, db)


@pytest.mark.parametrize("items", [dict(unit=0), dict(unit=-5), dict(unit=100, freight=-1), dict(unit=100, gift=1), dict(freight=10)])
def test_prices_make_sense(items):
    with pytest.raises(ValidationError):
        QuoteItems(**items)


def test_the_forms_cannot_flood_an_inbox(db, staff, unit, monkeypatch):
    monkeypatch.setattr(sys.modules[QuoteRequestService.__module__], "MAX_PER_EMAIL_PER_DAY", 3)
    ask = SourcingRequestCreate(contact_name="A", contact_email="Victim@example.com", model_description="Any")
    _ask(db, unit, email="victim@example.com")
    for _n in range(2):
        SourcingRequestController.create(ask, None, db, BackgroundTasks())
    for again in (lambda: _ask(db, unit, email="victim@example.com"), lambda: SourcingRequestController.create(ask, None, db, BackgroundTasks())):
        with _refused(429):
            again()
    assert _ask(db, unit, email="someone-else@example.com").id


def test_a_failed_alert_does_not_lose_the_question(db, staff, unit, monkeypatch):
    monkeypatch.setattr(NotificationService, "notify_staff", lambda *a, **k: 1 / 0)
    assert QuoteRequestService.get_for_staff(_ask(db, unit).id, db).status == "pending"


# ----------------------------------------------------------------- sourcing
def test_a_found_unit_becomes_a_normal_quote(db, staff, buyer):
    mail = BackgroundTasks()
    request = SourcingRequestController.create(SourcingRequestCreate(
        contact_name="Asha", contact_email="a@example.com", model_description="Hiace diesel", destination_country="KE"),
        buyer, db, mail)
    assert {m[0] for m in _mails(mail)} == {"sourcing_requests/confirmation", "sourcing_requests/staff_alert"}
    note = db.execute(select(Notification).where(Notification.recipient_id == staff.id)).scalar_one()
    assert note.action_url == f"/admin/sourcing/{request.id}"
    found = make_unit(db, "draft")  # bought for this buyer, not on the website
    db.commit()
    with _refused(422, "price term"):
        SourcingRequestController.offer(request.id, SourcingOfferCreate(unit_ref=found.slug), staff, db)
    with _refused(404):
        SourcingRequestController.offer(request.id, SourcingOfferCreate(unit_ref="nothing-here", incoterm="CFR"), staff, db)
    quote = SourcingRequestController.offer(
        request.id, SourcingOfferCreate(unit_ref=f"https://example.com/admin/stock/{found.slug}?x=1", incoterm="CFR"), staff, db)
    assert (quote.status, quote.sourcing_request_id, quote.notes, quote.user_id) == ("pending", request.id, "Hiace diesel", buyer.id)
    with _refused(409, "already been offered"):
        SourcingRequestController.offer(request.id, SourcingOfferCreate(unit_ref=found.slug, incoterm="CFR"), staff, db)
    seen = SourcingRequestController.get_for_staff(request.id, db)
    assert (seen.status, seen.offers[0].quote_request_id) == ("found", quote.id)
    assert _answer(db, quote, staff).status == "quoted"
    assert SourcingRequestController.update_status(request.id, SourcingRequestStatusUpdate(status="closed"), staff, db).status == "closed"


@pytest.mark.parametrize("status", ["offered", "valued", "sold", "archived"])
def test_only_our_own_units_can_be_offered(db, staff, status):
    request = SourcingRequestController.create(SourcingRequestCreate(
        contact_name="A", contact_email="a@example.com", model_description="Any", destination_country="KE", quote_type="FOB"),
        None, db, BackgroundTasks())
    unit = make_unit(db, status)
    db.commit()
    with _refused(409, status):
        SourcingRequestController.offer(request.id, SourcingOfferCreate(unit_ref=unit.slug), staff, db)


# ------------------------------------------------------------------- orders
def test_the_deposit_reserves_the_unit_and_tells_the_buyer_once(db, staff, buyer, unit):
    order = _order(db, unit, staff, buyer)
    assert (order.payment_status, order.unit_status, order.contact_whatsapp) == ("pending_invoice", "available", "+254 700 000000")
    assert QuoteRequestService.get_for_staff(order.quote_request_id, db).order_id == order.id
    with _refused(422, "invoice number"):
        _pay(db, order, staff, "invoiced")
    mail = BackgroundTasks()
    _pay(db, order, staff, "invoiced", invoice="MAS-1", mail=mail)
    assert mail.tasks == []
    paid = _pay(db, order, staff, "deposit_paid", mail=mail)
    assert paid.unit_status == "reserved"
    assert [m[0] for m in _mails(mail)] == ["orders/payment_received"]
    entry = db.execute(select(UnitStatusHistory).where(UnitStatusHistory.unit_id == unit.id)).scalar_one()
    assert (entry.to_status, entry.note, entry.changed_by) == ("reserved", f"Deposit received for order {order.id}", staff.id)
    _pay(db, order, staff, "paid", mail=mail)
    assert [m[1]["in_full"] for m in _mails(mail)] == [False, True]
    with _refused(409, "colleague"):
        _pay(db, order, staff, "paid", expected="invoiced")


def test_one_unit_is_never_sold_to_two_buyers(db, staff, unit):
    first, second = _order(db, unit, staff), _order(db, unit, staff, email="second@example.com")
    waiting = _answer(db, _ask(db, unit, email="third@example.com"), staff)
    _pay(db, first, staff, "deposit_paid", invoice="MAS-1")
    with _refused(409, "Another buyer"):
        _pay(db, second, staff, "deposit_paid", invoice="MAS-2")
    assert OrderService.get_for_staff(second.id, db).unit_taken and not OrderService.get_for_staff(first.id, db).unit_taken
    assert QuoteRequestService.get_for_staff(waiting.id, db).unit_taken
    with _refused(409, "Another buyer"):
        _answer(db, waiting, staff)
    with _refused(409, "Another buyer"):
        AdminOrderController.create_from_quote(OrderCreateFromQuote(quote_request_id=waiting.id, final_price_usd=1), staff, db)


def test_the_database_itself_refuses_a_second_payment(db, staff, unit):
    from sqlalchemy.exc import IntegrityError
    first, second = _order(db, unit, staff), _order(db, unit, staff, email="second@example.com")
    _pay(db, first, staff, "deposit_paid", invoice="MAS-1")
    db.get(Order, second.id).payment_status = "paid"
    with pytest.raises(IntegrityError):
        db.flush()


def test_one_quote_makes_one_order(db, staff, unit):
    order = _order(db, unit, staff)
    with _refused(409, f"already order {order.id}"):
        AdminOrderController.create_from_quote(
            OrderCreateFromQuote(quote_request_id=order.quote_request_id, final_price_usd=5), staff, db)
    with _refused(409, "Cancel the order"):
        QuoteRequestController.set_closed(order.quote_request_id, QuoteRequestClose(closed=True, reason="x"), staff, db)


def test_an_invoice_number_is_used_once(db, staff, unit):
    first, second = _order(db, unit, staff), _order(db, unit, staff, email="second@example.com")
    _pay(db, first, staff, "invoiced", invoice="MAS-1")
    with _refused(409, "already used"):
        _pay(db, second, staff, "invoiced", invoice="MAS-1")
    assert OrderService.get_for_staff(second.id, db).payment_status == "pending_invoice"


def test_nothing_ships_before_the_deposit(db, staff, unit):
    order, mail = _order(db, unit, staff), BackgroundTasks()
    with _refused(409, "deposit"):
        _ship(db, order, staff, "booked")
    _pay(db, order, staff, "deposit_paid", invoice="MAS-1")
    for step in ("booked", "loaded", "departed", "arrived", "customs_clearance", "delivered"):
        _ship(db, order, staff, step, mail)
    _ship(db, order, staff, "delivered", mail, expected="arrived")  # the same click twice
    assert len(_mails(mail)) == 6
    with _refused(409, "Shipping has started"):
        _pay(db, order, staff, "invoiced")


def test_cancelling_puts_the_unit_back_on_sale(db, staff, buyer, unit):
    order = _order(db, unit, staff, buyer)
    _pay(db, order, staff, "deposit_paid", invoice="MAS-1")
    cancelled = AdminOrderController.cancel(order.id, OrderCancel(reason="Buyer backed out, deposit returned"), staff, db)
    assert (cancelled.unit_status, cancelled.cancel_reason) == ("available", "Buyer backed out, deposit returned")
    assert QuoteRequestService.get_for_staff(order.quote_request_id, db).status == "quoted"
    for change in (lambda: _pay(db, order, staff, "paid"), lambda: _ship(db, order, staff, "booked"),
                   lambda: AdminOrderController.cancel(order.id, OrderCancel(reason="again"), staff, db)):
        with _refused(409, "cancelled"):
            change()
    again = AdminOrderController.create_from_quote(
        OrderCreateFromQuote(quote_request_id=order.quote_request_id, final_price_usd=9_000), staff, db)
    assert _pay(db, again, staff, "deposit_paid", invoice="MAS-2").unit_status == "reserved"
    assert OrderService.get_by_id(order.id, buyer, db).cancelled_at is not None
    assert not hasattr(OrderService.get_by_id(order.id, buyer, db), "cancel_reason")


def test_a_loaded_or_sold_unit_cannot_be_cancelled(db, staff, unit):
    order = _order(db, unit, staff)
    _pay(db, order, staff, "paid", invoice="MAS-1")
    _ship(db, order, staff, "loaded")
    with _refused(409, "loaded"):
        AdminOrderController.cancel(order.id, OrderCancel(reason="x"), staff, db)


def test_a_mistaken_payment_can_be_taken_back(db, staff, unit):
    order = _order(db, unit, staff)
    _pay(db, order, staff, "deposit_paid", invoice="MAS-1")
    assert _pay(db, order, staff, "invoiced").unit_status == "available"
    assert db.get(Unit, unit.id).status == "available"


def test_lists_split_open_finished_and_cancelled(db, staff, unit):
    open_, gone = _order(db, unit, staff), _order(db, unit, staff, email="second@example.com")
    AdminOrderController.cancel(gone.id, OrderCancel(reason="x"), staff, db)
    ids = lambda view: {o.id for o in OrderService.list_for_staff(view, None, 50, db).items}  # noqa: E731
    assert open_.id in ids("open") and gone.id in ids("cancelled") and gone.id not in ids("open")
    _pay(db, open_, staff, "paid", invoice="MAS-1")
    _ship(db, open_, staff, "delivered")
    assert open_.id in ids("finished") and open_.id not in ids("open")
    assert OrderService.list_for_staff(None, None, 1, db).next_cursor is not None


def test_buyers_see_only_their_own_orders_and_their_saved_address(db, staff, buyer, unit):
    order, stranger = _order(db, unit, staff, buyer), make_user(db, "buyer")
    db.commit()
    address = OrderFulfillmentDetailInput(
        consignee_name="Asha", consignee_phone="+254 1", shipping_address_line1="1 Moi Ave", shipping_address_line2="", shipping_city="Mombasa")
    OrderService.submit_fulfillment_details(order.id, address, buyer, db)
    seen = OrderService.get_by_id(order.id, buyer, db)
    assert (seen.fulfillment_details.shipping_city, seen.fulfillment_details.shipping_address_line2) == ("Mombasa", None)
    for call in (lambda: OrderService.get_by_id(order.id, stranger, db),
                 lambda: OrderService.submit_fulfillment_details(order.id, address, stranger, db),
                 lambda: QuoteRequestService.get_by_id(order.quote_request_id, stranger, db)):
        with _refused(403):
            call()
    _pay(db, order, staff, "deposit_paid", invoice="MAS-1")
    _ship(db, order, staff, "departed")
    with _refused(409, "already loaded"):
        OrderService.submit_fulfillment_details(order.id, address, buyer, db)


def test_only_a_purchase_can_be_reviewed(db, staff, buyer, unit):
    quote = _ask(db, unit, buyer)
    review = ReviewCreate(quote_request_id=quote.id, reviewer_name="Asha", body="Very good service", rating=5)
    QuoteRequestController.set_closed(quote.id, QuoteRequestClose(closed=True, reason="No answer"), staff, db)
    with _refused(409, "once it is an order"):
        ReviewService.create(review, buyer, db)
    QuoteRequestController.set_closed(quote.id, QuoteRequestClose(closed=False), staff, db)
    AdminOrderController.create_from_quote(OrderCreateFromQuote(quote_request_id=quote.id, final_price_usd=5), staff, db)
    assert ReviewService.create(review, buyer, db).status == "pending"


# ------------------------------------------------------------------ the rest
def test_every_staff_route_needs_a_staff_login():
    from app.Utils.Helpers import require_staff
    from routes.api.v0.admin import orders, quotes
    for route in (*orders.router.routes, *quotes.router.routes):
        assert require_staff in {d.call for d in route.dependant.dependencies}, route.path


def test_a_sign_in_link_is_really_sent(db, monkeypatch):
    ask, mail = MagicLinkRequest(email="someone@example.com"), BackgroundTasks()
    monkeypatch.setattr(settings, "SITE_URL", None)
    with _refused(503):
        AuthController.request_magic_link(ask, db, mail)
    monkeypatch.setattr(settings, "SITE_URL", "https://site.test/")
    for _ in range(8):
        AuthController.request_magic_link(ask, db, mail)
    sent = _mails(mail)
    assert len(sent) == 5  # an inbox can't be flooded
    assert sent[0][1]["link"].startswith("https://site.test/api/v0/auth/magic-link/verify?token=")
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "console")
    with _refused(503):  # it would be written to the log
        AuthController.request_magic_link(MagicLinkRequest(email="other@example.com"), db, mail)

# Equipment features: staff tick what a unit has, buyers see it, and a restart never brings back what was removed.
import sys

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.Controllers.admin.AdminStockController import AdminStockController
from app.Models import AuditLog, Feature, UnitFeature
from app.Schemas.stock import UnitFeaturesUpdate
from app.Services.StockService import StockService
from app.Utils.db_initialization import initialize_default_unit_features
from tests.stock.helpers import make_unit, make_user


@pytest.fixture
def staff(db):
    user = make_user(db, staff_role="sales")
    db.commit()
    return user


def _id(db, name):
    return db.execute(select(Feature.id).where(Feature.name == name)).scalar_one()


def _change(db, unit, staff, add=(), remove=()):
    data = UnitFeaturesUpdate(add=[_id(db, n) for n in add], remove=[_id(db, n) for n in remove])
    AdminStockController.update_features(unit.id, data, staff, db)
    db.expire_all()
    return {f.name for f in StockService.get_by_slug(unit.slug, db).features}


def test_buyers_see_what_staff_ticked(db, staff):
    unit = make_unit(db, "available")
    assert _change(db, unit, staff, add=["Air Conditioning", "ABS"]) == {"Air Conditioning", "ABS"}
    assert _change(db, unit, staff, add=["ABS", "Airbags"], remove=["Air Conditioning"]) == {"ABS", "Airbags"}
    assert _change(db, unit, staff, add=["Air Conditioning"], remove=["Turbo"]) == {"ABS", "Airbags", "Air Conditioning"}
    logged = [a.changed_fields for a in db.execute(
        select(AuditLog).where(AuditLog.entity_type == "unit", AuditLog.entity_id == unit.id).order_by(AuditLog.id)).scalars()]
    assert logged == [
        {"features_added": ["ABS", "Air Conditioning"]},
        {"features_added": ["Airbags"], "features_removed": ["Air Conditioning"]},
        {"features_added": ["Air Conditioning"]},
    ]


@pytest.mark.parametrize("category, has, lacks", [
    ("vehicle", {"Air Conditioning", "Airbags", "Backup Camera"}, {"Hydraulic Breaker"}),
    ("equipment", {"Air Conditioning", "Hydraulic Breaker", "Backup Camera"}, {"Airbags"}),
])
def test_each_kind_of_unit_has_its_own_list(db, staff, category, has, lacks):
    names = {f.name for f in StockService.feature_catalog(category, db)}
    assert has <= names and not lacks & names
    unit = make_unit(db, "available", category=category)
    with pytest.raises(HTTPException, check=lambda e: e.status_code == 409):
        _change(db, unit, staff, add=lacks)


def test_contradictions_and_unknown_features_are_refused(db, staff):
    unit = make_unit(db, "available")
    abs_id = _id(db, "ABS")
    db.commit()
    for data, code in ((UnitFeaturesUpdate(add=[abs_id], remove=[abs_id]), 422), (UnitFeaturesUpdate(add=[10**9]), 409)):
        with pytest.raises(HTTPException, check=lambda e: e.status_code == code):
            AdminStockController.update_features(unit.id, data, staff, db)


def test_restart_does_not_bring_back_a_removed_feature(db, staff, monkeypatch):

    unit = make_unit(db, "available")
    module = sys.modules[initialize_default_unit_features.__module__]
    monkeypatch.setattr(module, "DEFAULT_UNIT_FEATURES", [{"unit_slug": unit.slug, "feature_name": "ABS"}])
    initialize_default_unit_features(db)
    assert _change(db, unit, staff) == {"ABS"}
    assert _change(db, unit, staff, remove=["ABS"]) == set()
    initialize_default_unit_features(db)
    assert _change(db, unit, staff) == set()
    assert db.get(UnitFeature, (unit.id, _id(db, "ABS"))).deleted_by == staff.id


def test_every_feature_has_a_japanese_name(db):
    assert db.execute(select(Feature.name).where(Feature.deleted_at.is_(None), Feature.name_ja.is_(None))).all() == []

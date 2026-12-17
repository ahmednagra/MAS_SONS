# app/Utils/db_initialization/unit_features.py
# Seed unit_features from DEFAULT_UNIT_FEATURES. A feature staff have since removed keeps its row, so it is not put back.
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.Models import Feature, Unit, UnitFeature
from app.Utils.Logger import logger
from app.Utils.dictionaries import DEFAULT_UNIT_FEATURES


def initialize_default_unit_features(db: Session) -> None:
    """Resolve slug/name pairs to ids once, then insert the links that were never there."""
    try:
        unit_ids = dict(db.execute(select(Unit.slug, Unit.id)).all())
        feature_ids = dict(db.execute(select(Feature.name, Feature.id)).all())
        existing = set(db.execute(select(UnitFeature.unit_id, UnitFeature.feature_id)).tuples())

        wanted = {
            (unit_ids[link["unit_slug"]], feature_ids[link["feature_name"]])
            for link in DEFAULT_UNIT_FEATURES
            if link["unit_slug"] in unit_ids and link["feature_name"] in feature_ids
        }
        missing = [pair for pair in wanted if pair not in existing]

        db.add_all(UnitFeature(unit_id=u, feature_id=f) for u, f in missing)
        db.commit()
        logger.info(f"Unit features seeded: {len(missing)} inserted")
    except Exception as e:
        db.rollback()
        logger.error(f"Error initializing unit_features: {e}")
        raise

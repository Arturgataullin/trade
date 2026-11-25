import unittest
from unittest.mock import patch

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.base import Base
from backend.app.models import Asset, Instrument, Simulation, User
from backend.scripts import seed_demo, seed_market


class DemoSeedTests(unittest.TestCase):
    def test_seed_is_repeatable_and_creates_a_runnable_configuration(self):
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool,
        )
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine, autoflush=False)
        try:
            with (
                patch.object(seed_market, "SessionLocal", factory),
                patch.object(seed_demo, "SessionLocal", factory),
                patch.dict("os.environ", {
                    "DEMO_EMAIL": "demo@example.org",
                    "DEMO_PASSWORD": "demo-password-123",
                }),
            ):
                seed_demo.main()
                seed_demo.main()

            with factory() as db:
                self.assertEqual(db.scalar(select(func.count(User.id))), 1)
                self.assertEqual(db.scalar(select(func.count(Asset.id))), 3)
                self.assertEqual(db.scalar(select(func.count(Instrument.id))), 2)
                self.assertEqual(db.scalar(select(func.count(Simulation.id))), 1)
                simulation = db.scalar(select(Simulation))
                self.assertEqual(simulation.duration_steps, 100)
                self.assertEqual(len(simulation.instrument_configs), 2)
                self.assertEqual(len(simulation.background_profiles), 1)
                self.assertEqual(simulation.test_strategy.strategy_type, "trend_following")
        finally:
            engine.dispose()

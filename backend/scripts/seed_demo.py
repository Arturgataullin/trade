"""Create a sample user and experiment; never run automatically in production."""

import os

from sqlalchemy import select

from backend.app.db.session import SessionLocal
from backend.app.models.instrument import Instrument
from backend.app.models.simulation import Simulation
from backend.app.schemas.auth import UserCreate
from backend.app.schemas.simulation import SimulationWrite
from backend.app.services.auth import get_user_by_email, register_user
from backend.app.services.simulations import create_simulation
from backend.scripts.seed_market import main as seed_market


DEMO_NAME = "Демо: BTC/USD и ETH/USD"


def main() -> None:
    email = os.environ.get("DEMO_EMAIL")
    password = os.environ.get("DEMO_PASSWORD")
    if not email or not password:
        raise SystemExit("Set DEMO_EMAIL and DEMO_PASSWORD before seeding demo data")
    credentials = UserCreate(email=email, password=password)
    steps = int(os.environ.get("DEMO_STEPS", "100"))
    if steps < 1:
        raise SystemExit("DEMO_STEPS must be positive")

    seed_market()
    with SessionLocal() as db:
        user = get_user_by_email(db, str(credentials.email))
        if user is None:
            user = register_user(db, credentials)
        existing = db.scalar(select(Simulation.id).where(
            Simulation.owner_id == user.id, Simulation.name == DEMO_NAME,
        ))
        if existing is not None:
            print(f"Demo experiment already exists: {existing}")
            return

        instruments = list(db.scalars(select(Instrument).order_by(Instrument.id)))
        by_pair = {
            (item.base_asset.symbol, item.quote_asset.symbol): item.id
            for item in instruments
        }
        config = SimulationWrite.model_validate({
            "name": DEMO_NAME,
            "duration_steps": steps,
            "seed": 42,
            "background_initial_quote_balance": 100000,
            "background_min_order_volume": 0.01,
            "background_max_order_volume": 0.1,
            "test_initial_quote_balance": 100000,
            "test_min_order_volume": 0.01,
            "test_max_order_volume": 0.1,
            "instrument_configs": [
                {
                    "instrument_id": by_pair[(base, "USD")],
                    "initial_price": price,
                    "background_initial_base_balance": 10,
                    "test_initial_base_balance": 10,
                }
                for base, price in (("BTC", 60000), ("ETH", 3000))
            ],
            "background_profiles": [{
                "agent_count": 10,
                "strategy_type": "random",
                "buy_probability": 45,
                "sell_probability": 45,
                "hold_probability": 10,
                "price_deviation_pct": 1,
            }],
            "test_strategy": {
                "strategy_type": "trend_following",
                "trend_window": 3,
                "trend_threshold_pct": 0.5,
            },
        })
        simulation = create_simulation(db, user.id, config)
        print(f"Demo experiment created: {simulation.id} for {user.email}")


if __name__ == "__main__":
    main()

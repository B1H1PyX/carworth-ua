"""A small synthetic market with known pricing rules, so tests need no network or real ads."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from carworth.data.cleaning import clean
from carworth.domain.words import word_codes
from carworth.model.artifact import Predictor
from carworth.services import pipeline

ROUNDS = 40
# Description -> its effect on the price.
TEXTS = {
    "Гарний стан, не битий": 1.1,
    "Потребує ремонту двигуна, гниль": 0.7,
    "Продам авто, торг": 1.0,
}


def packed(text: str) -> bytes:
    return np.array(word_codes(text), "<u2").tobytes()


NEW_PRICE = {("Toyota", "Camry"): 32_000, ("BMW", "X5"): 65_000, ("ЗАЗ", "Lanos"): 9_000}


def market(size: int = 6_000) -> pd.DataFrame:
    rng = np.random.default_rng(1)
    kinds = list(NEW_PRICE)
    rows = []
    for number in range(size):
        make, model = kinds[int(rng.integers(len(kinds)))]
        year = int(rng.integers(2004, 2025))
        km = int(max(1_000, (2026 - year) * 15_000 * rng.uniform(0.5, 1.5)))
        accident = bool(rng.random() < 0.15)
        price = NEW_PRICE[make, model] * 0.92 ** (2026 - year) * (1 - km / 1_500_000)
        text = None if number % 5 == 0 else list(TEXTS)[int(rng.integers(len(TEXTS)))]
        price *= TEXTS.get(text or "", 1.0)
        price *= (0.75 if accident else 1.0) * rng.lognormal(0, 0.08)
        rows.append(
            {
                "source": "olx" if number % 4 == 0 else "autoria",
                "url": f"https://example.test/{number}",
                "title": f"{make} {model} {year}",
                "make": make,
                "model": model,
                "make_slug": {"ЗАЗ": "zaz"}.get(make, make.lower()),
                "model_slug": model.lower(),
                "year": year,
                "price_usd": round(price),
                "mileage_km": km,
                "fuel": "petrol" if number % 3 else "diesel",
                "engine_l": None if number % 7 == 0 else 1.97,
                "gearbox": "automatic",
                "body": None if number % 11 == 0 else "sedan",
                "city": "Львів",
                "region": "Львівська" if number % 2 else "Київська",
                "accident": 1 if accident else None,
                "photo_url": None,
                "power_hp": None if number % 3 else 150,
                "drivable": None,
                "words": packed(text) if text else None,
            }
        )
    return pd.DataFrame(rows)


@pytest.fixture(scope="session")
def ads() -> pd.DataFrame:
    return market()


@pytest.fixture(scope="session")
def cars(ads: pd.DataFrame) -> pd.DataFrame:
    return clean(ads)


@pytest.fixture(scope="session")
def model_dir(ads: pd.DataFrame, tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("model")
    pipeline.run(ads, out, rounds=ROUNDS, check=False)
    return out


@pytest.fixture(scope="session")
def predictor(model_dir: Path) -> Predictor:
    return Predictor.load(model_dir)


@pytest.fixture
def database(tmp_path: Path, ads: pd.DataFrame) -> Path:
    path = tmp_path / "carscope.db"
    stored = ads.head(50).copy()
    stored["last_seen_at"] = "2026-12-16 05:00:00"
    stored.loc[0, "last_seen_at"] = "2026-11-01 05:00:00"
    with closing(sqlite3.connect(path)) as connection:
        details = stored[["power_hp", "drivable", "words"]]
        stored.drop(columns=details.columns).to_sql("listings", connection, index_label="id")
        details.to_sql("listing_details", connection, index_label="listing_id")
    return path

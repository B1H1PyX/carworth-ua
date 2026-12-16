"""Keeps ads whose price is the price of a whole, drivable car."""

from __future__ import annotations

import zlib

import pandas as pd

PRICE_RANGE = (500, 250_000)
YEAR_RANGE = (1985, 2027)
MAX_MILEAGE_KM = 700_000
POWER_RANGE = (20, 1_200)
# Parts, leases, first instalments and wrecks: the number in these ads is not a car price.
NOT_A_CAR_PRICE = (
    r"запчаст|розбор|разбор|не ?розмитн|не ?растамож|перший внесок|первый взнос|під виплат"
    r"|розстрочк|рассрочк|під викуп|под выкуп|оренд|аренд|не на ходу|під відновл|під ремонт"
    r"|после дтп|після дтп|донор"
)


def clean(ads: pd.DataFrame) -> pd.DataFrame:
    """Plausible ads with the keys used for encoding and for leak-free splits."""
    keep = (
        ads["price_usd"].between(*PRICE_RANGE)
        & ads["year"].between(*YEAR_RANGE)
        & ads["mileage_km"].between(0, MAX_MILEAGE_KM)
        & ~ads["title"].fillna("").str.lower().str.contains(NOT_A_CAR_PRICE, regex=True)
    )
    cars = ads[keep].reset_index(drop=True).copy()
    cars["damaged"] = cars["accident"].fillna(0).astype(int)
    # Sources mix 1.97 and 2.0 for the same engine, and owners know only the rounded size.
    cars["engine_l"] = cars["engine_l"].round(1)
    cars["not_running"] = (cars["drivable"] == 0).astype(int)
    cars["power_hp"] = cars["power_hp"].where(cars["power_hp"].between(*POWER_RANGE))
    cars["words"] = cars["words"].map(lambda words: words if isinstance(words, bytes) else b"")
    cars["model_key"] = cars["make_slug"] + "|" + cars["model_slug"]
    cars["generation_key"] = cars["model_key"] + "|" + (cars["year"] // 4).astype(str)
    cars["identity"] = _identity(cars)
    return cars


def _identity(cars: pd.DataFrame) -> pd.Series[int]:
    """Same number for ads that are probably the same car.

    One in five cars is advertised more than once. If copies fell on both sides of a
    split, the model would be tested on cars it has already seen.
    """
    text = (
        cars["model_key"]
        + "|"
        + cars["year"].astype(str)
        + "|"
        + (cars["mileage_km"] // 1000).astype(str)
        + "|"
        + cars["fuel"].fillna("")
    )
    return text.map(lambda value: zlib.crc32(value.encode())).astype("int64")

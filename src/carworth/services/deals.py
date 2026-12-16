"""Finds ads priced below the range the model expects for such a car."""

from __future__ import annotations

import struct
from collections.abc import Callable, Sequence
from typing import Any

import pandas as pd

from carworth.domain.car import Car, Text
from carworth.model.artifact import MIN_ADS, Estimate

MAX_DEALS = 1_500
MIN_PRICE = 2_000
MIN_MODEL_ADS = 5 * MIN_ADS
# Far below the market is rarely a bargain: usually it is a wreck, a typo or a scam.
MAX_DISCOUNT = 0.4


def find_deals(
    cars: pd.DataFrame,
    expected: pd.DataFrame,
    estimate: Callable[[Car], Estimate],
    read: Callable[[Sequence[int]], Text | None],
) -> list[dict[str, Any]]:
    """Best discounts first.

    ``expected`` is out-of-fold (see ``training``) and decides what counts as cheap.
    ``estimate`` is the published model: the card must show the price a visitor gets when
    entering the same car, so ads on which the two disagree are dropped.
    """
    ads = cars.join(expected)
    ads["discount"] = 1 - ads["price_usd"] / ads["mid"]
    popular = ads["model_key"].map(ads["model_key"].value_counts()) >= MIN_MODEL_ADS
    chosen = ads[
        popular
        & (ads["price_usd"] < ads["low"])
        & (ads["price_usd"] >= MIN_PRICE)
        & (ads["discount"] <= MAX_DISCOUNT)
        & (ads["damaged"] == 0)
        & (ads["not_running"] == 0)
    ]
    chosen = chosen.sort_values("discount", ascending=False).drop_duplicates("identity")
    deals: list[dict[str, Any]] = []
    for ad in chosen.to_dict("records"):
        words = ad["words"]
        text = read(struct.unpack(f"<{len(words) // 2}H", words))
        published = estimate(_car(ad, text))
        if published.mid * (1 - MAX_DISCOUNT) <= ad["price_usd"] < published.low:
            deals.append(_row(ad, published, text))
            if len(deals) == MAX_DEALS:
                break
    return sorted(deals, key=lambda deal: float(deal["price"]) / float(deal["mid"]))


def _car(ad: dict[Any, Any], text: Text | None) -> Car:
    return Car(
        make_slug=str(ad["make_slug"]),
        model_slug=str(ad["model_slug"]),
        year=int(ad["year"]),
        mileage_km=int(ad["mileage_km"]),
        fuel=_text(ad["fuel"]),
        engine_l=_number(ad["engine_l"]),
        gearbox=_text(ad["gearbox"]),
        body=_text(ad["body"]),
        region=_text(ad["region"]),
        power_hp=None if pd.isna(ad["power_hp"]) else int(ad["power_hp"]),
        text=text,
    )


def _row(ad: dict[Any, Any], published: Estimate, text: Text | None) -> dict[str, Any]:
    return {
        "url": str(ad["url"]),
        "photo": _text(ad["photo_url"]),
        "source": str(ad["source"]),
        "key": str(ad["model_key"]),
        "make": str(ad["make"]),
        "model": str(ad["model"]),
        "year": int(ad["year"]),
        "km": int(ad["mileage_km"]),
        "fuel": _text(ad["fuel"]),
        "engine": _number(ad["engine_l"]),
        "power": None if pd.isna(ad["power_hp"]) else int(ad["power_hp"]),
        "text": list(text) if text else None,
        "gearbox": _text(ad["gearbox"]),
        "body": _text(ad["body"]),
        "city": _text(ad["city"]),
        "region": _text(ad["region"]),
        "price": int(ad["price_usd"]),
        "low": published.low,
        "mid": published.mid,
    }


def _text(value: Any) -> str | None:
    return None if pd.isna(value) else str(value)


def _number(value: Any) -> float | None:
    return None if pd.isna(value) else float(value)

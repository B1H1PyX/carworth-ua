"""Turns the form fields of a car into the numbers the trees see.

Make and model (thousands of values) become price levels: how much dearer or cheaper than
the average car of the same year this make, model and generation is, in log price. Rare
models borrow from their make, so a model with three ads does not get a wild level.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import pandas as pd

from carworth.domain.car import BODIES, FUELS, GEARBOXES, Car, code, generation_key

FEATURES = (
    "year", "mileage_km", "engine_l", "damaged", "olx", "fuel", "gearbox", "body", "region",
    "make_level", "model_level", "generation_level", "not_running", "power_hp",
)  # fmt: skip
# How many average ads a group must outweigh before its own level dominates.
SMOOTHING = {"make": 20.0, "model": 8.0, "generation": 6.0}
FOLDS = 5


@dataclass(frozen=True, slots=True)
class Encoder:
    regions: list[str]
    makes: dict[str, float]
    models: dict[str, float]
    generations: dict[str, float]

    @classmethod
    def fit(cls, cars: pd.DataFrame) -> Encoder:
        log_price = cars["price_usd"].astype(float).map(math.log)
        # Compare with cars of the same year, or a make of old cars would look cheap.
        gap = log_price - log_price.groupby(cars["year"]).transform("mean")
        makes = _levels(gap, cars["make_slug"], pd.Series(0.0, cars.index), SMOOTHING["make"])
        make_prior = cars["make_slug"].map(makes)
        models = _levels(gap, cars["model_key"], make_prior, SMOOTHING["model"])
        model_prior = cars["model_key"].map(models)
        generations = _levels(gap, cars["generation_key"], model_prior, SMOOTHING["generation"])
        return cls(
            regions=sorted(cars["region"].dropna().unique()),
            makes=makes,
            models=models,
            generations=generations,
        )

    def transform(self, cars: pd.DataFrame) -> pd.DataFrame:
        make = cars["make_slug"].map(self.makes).fillna(0.0)
        model = cars["model_key"].map(self.models).fillna(make)
        generation = cars["generation_key"].map(self.generations).fillna(model)
        return pd.DataFrame(
            {
                "year": cars["year"].astype(float),
                "mileage_km": cars["mileage_km"].astype(float),
                "engine_l": cars["engine_l"].astype(float).fillna(-1.0),
                "damaged": cars["damaged"].astype(float),
                "olx": (cars["source"] == "olx").astype(float),
                "fuel": _codes(cars["fuel"], FUELS),
                "gearbox": _codes(cars["gearbox"], GEARBOXES),
                "body": _codes(cars["body"], BODIES),
                "region": _codes(cars["region"], tuple(self.regions)),
                "make_level": make,
                "model_level": model,
                "generation_level": generation,
                "not_running": cars["not_running"].astype(float),
                "power_hp": cars["power_hp"].astype(float).fillna(-1.0),
            },
            index=cars.index,
        )[list(FEATURES)]

    def row(self, car: Car) -> list[float]:
        """The same numbers for one car, without pandas (mirrored in web/src/model.ts)."""
        make = self.makes.get(car.make_slug, 0.0)
        model = self.models.get(car.model_key, make)
        generation = self.generations.get(generation_key(car.model_key, car.year), model)
        return [
            float(car.year),
            float(car.mileage_km),
            -1.0 if car.engine_l is None else car.engine_l,
            float(car.damaged),
            0.0,  # priced as on AUTO.RIA, the larger market
            code(car.fuel, FUELS),
            code(car.gearbox, GEARBOXES),
            code(car.body, BODIES),
            code(car.region, self.regions),
            make,
            model,
            generation,
            float(car.not_running),
            -1.0 if car.power_hp is None else float(car.power_hp),
        ]

    def to_dict(self) -> dict[str, Any]:
        return {
            "regions": self.regions,
            "makes": self.makes,
            "models": self.models,
            "generations": self.generations,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Encoder:
        return cls(
            regions=list(data["regions"]),
            makes=dict(data["makes"]),
            models=dict(data["models"]),
            generations=dict(data["generations"]),
        )


def fit_transform(cars: pd.DataFrame) -> tuple[Encoder, pd.DataFrame]:
    """Encoder for prediction, plus training features computed without self-reference.

    Each car's levels come from the other folds. Otherwise its own price would leak into
    its features and the trees would trust the levels far too much.
    """
    fold = (cars["identity"] // 10) % FOLDS
    parts = []
    for number in range(FOLDS):
        inside = fold == number
        if inside.any() and (~inside).any():
            parts.append(Encoder.fit(cars[~inside]).transform(cars[inside]))
    encoder = Encoder.fit(cars)
    features = pd.concat(parts).loc[cars.index]
    # Region codes must mean the same in every fold.
    features["region"] = _codes(cars["region"], tuple(encoder.regions))
    return encoder, features


def _levels(
    gap: pd.Series[float], keys: pd.Series[str], prior: pd.Series[float], weight: float
) -> dict[str, float]:
    groups = pd.DataFrame({"key": keys, "gap": gap, "prior": prior}).groupby("key")
    total, count, base = groups["gap"].sum(), groups["gap"].count(), groups["prior"].first()
    levels = (total + weight * base) / (count + weight)
    return {str(key): round(float(value), 5) for key, value in levels.items()}


def _codes(values: pd.Series[Any], options: tuple[str, ...]) -> pd.Series[float]:
    table = {option: float(i) for i, option in enumerate(options)}
    return values.map(table).astype(float).fillna(-1.0)

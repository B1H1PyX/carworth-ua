"""Trains the price model and measures it on cars it has never seen."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import lightgbm as lgb
import numpy as np
import numpy.typing as npt
import pandas as pd

from carworth.model.encoder import FEATURES, Encoder, fit_transform

logger = logging.getLogger(__name__)
Array = npt.NDArray[np.float64]

# The middle estimate and the two ends of the price range.
QUANTILES = {"low": 0.1, "mid": 0.5, "high": 0.9}
COVERAGE = 0.8
ROUNDS = 400
DEAL_FOLDS = 5
_PARAMS: dict[str, Any] = {
    "learning_rate": 0.12,
    "num_leaves": 63,
    "min_data_in_leaf": 30,
    "feature_fraction": 0.8,
    "bagging_fraction": 0.8,
    "bagging_freq": 1,
    "verbose": -1,
    "seed": 7,
    "deterministic": True,
    "force_row_wise": True,
}


@dataclass(frozen=True, slots=True)
class PriceModel:
    encoder: Encoder
    boosters: dict[str, Any]
    # Widens (or narrows) the range so it holds the promised share of real prices.
    margin: float = 0.0

    def predict(self, cars: pd.DataFrame) -> dict[str, Array]:
        return self._range(self.encoder.transform(cars))

    def _range(self, features: pd.DataFrame) -> dict[str, Array]:
        matrix = features.to_numpy()
        raw = np.sort(np.stack([self.boosters[name].predict(matrix) for name in QUANTILES]), axis=0)
        return {
            "low": np.exp(np.minimum(raw[0] - self.margin, raw[1])),
            "mid": np.exp(raw[1]),
            "high": np.exp(np.maximum(raw[2] + self.margin, raw[1])),
        }


def train(cars: pd.DataFrame, *, rounds: int = ROUNDS, margin: float = 0.0) -> PriceModel:
    encoder, features = fit_transform(cars)
    target = np.log(cars["price_usd"].to_numpy(dtype=float))
    boosters = {}
    for name, alpha in QUANTILES.items():
        dataset = lgb.Dataset(features.to_numpy(), target, feature_name=list(FEATURES))
        boosters[name] = lgb.train(
            _PARAMS | {"objective": "quantile", "alpha": alpha}, dataset, rounds
        )
    return PriceModel(encoder, boosters, margin)


@dataclass(frozen=True, slots=True)
class Evaluation:
    margin: float
    metrics: dict[str, Any]


def evaluate(cars: pd.DataFrame, *, rounds: int = ROUNDS) -> Evaluation:
    """80% of cars train, 10% calibrate the range, 10% give the published numbers."""
    bucket = cars["identity"] % 10
    training, calibration, test = cars[bucket < 8], cars[bucket == 8], cars[bucket == 9]
    model = train(training, rounds=rounds)
    margin = _margin(model, calibration)
    calibrated = PriceModel(model.encoder, model.boosters, margin)
    predicted = calibrated.predict(test)
    actual = test["price_usd"].to_numpy(dtype=float)
    inside = (actual >= predicted["low"]) & (actual <= predicted["high"])
    metrics = {
        "train_cars": len(training),
        "test_cars": len(test),
        "model": errors(actual, predicted["mid"]),
        "baseline": errors(actual, median_baseline(training, test)),
        "range_coverage": round(float(inside.mean()), 4),
        "range_target": COVERAGE,
        "by_price": _by_price(actual, predicted["mid"]),
    }
    logger.info("evaluation: %s", metrics)
    return Evaluation(margin, metrics)


def out_of_fold(
    cars: pd.DataFrame, margin: float, *, rounds: int = ROUNDS, folds: int = DEAL_FOLDS
) -> pd.DataFrame:
    """Price range of every car from a model that did not train on that car.

    Comparing an ad with a model that has memorised it would hide the best deals.
    """
    result = pd.DataFrame(index=cars.index, columns=list(QUANTILES), dtype=float)
    for number, (inside, outside) in enumerate(_folds(cars, folds)):
        logger.info("out-of-fold %d/%d", number + 1, folds)
        predicted = train(cars[outside], rounds=rounds, margin=margin).predict(cars[inside])
        for name, values in predicted.items():
            result.loc[inside, name] = values
    return result


def errors(actual: Array, predicted: Array) -> dict[str, float]:
    share = np.abs(predicted - actual) / actual
    return {
        "median_error": round(float(np.median(share)), 4),
        "mean_error": round(float(share.mean()), 4),
        "mean_error_usd": round(float(np.abs(predicted - actual).mean())),
        "within_10": round(float((share <= 0.1).mean()), 4),
        "within_20": round(float((share <= 0.2).mean()), 4),
    }


def median_baseline(training: pd.DataFrame, test: pd.DataFrame) -> Array:
    """What you would do without ML: the median price of this model and year."""
    by_year = training.groupby(["model_key", "year"])["price_usd"].median()
    by_model = training.groupby("model_key")["price_usd"].median()
    keys = pd.MultiIndex.from_frame(test[["model_key", "year"]])
    guess = pd.Series(by_year.reindex(keys).to_numpy(), index=test.index)
    guess = guess.fillna(test["model_key"].map(by_model)).fillna(training["price_usd"].median())
    return guess.to_numpy(dtype=float)


def _margin(model: PriceModel, calibration: pd.DataFrame) -> float:
    """Conformalised quantile regression: how far real prices stick out of the raw range."""
    predicted = model.predict(calibration)
    actual = np.log(calibration["price_usd"].to_numpy(dtype=float))
    miss = np.maximum(np.log(predicted["low"]) - actual, actual - np.log(predicted["high"]))
    level = min(1.0, COVERAGE * (1 + 1 / len(miss)))
    return float(np.quantile(miss, level))


def _by_price(actual: Array, predicted: Array) -> list[dict[str, float]]:
    bands = [(0, 5_000), (5_000, 15_000), (15_000, 40_000), (40_000, float("inf"))]
    rows = []
    for low, high in bands:
        inside = (actual >= low) & (actual < high)
        if inside.any():
            top = {} if high == float("inf") else {"to": high}
            rows.append(
                {"from": low, **top, "cars": int(inside.sum())}
                | errors(actual[inside], predicted[inside])
            )
    return rows


def _folds(cars: pd.DataFrame, folds: int) -> Iterator[tuple[Any, Any]]:
    number = (cars["identity"] // 1000) % folds
    for fold in range(folds):
        yield number == fold, number != fold

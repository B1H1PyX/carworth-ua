from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from carworth.domain.car import Car
from carworth.model import training
from carworth.model.artifact import Predictor, UnknownModelError, round_price
from carworth.model.encoder import FEATURES, Encoder, fit_transform
from carworth.model.trees import Forest, _round_up
from tests.conftest import ROUNDS

CAMRY = Car("toyota", "camry", 2016, 150_000, "petrol", 2.0, "automatic", "sedan", "Київська")


def car_of(ad: pd.Series) -> Car:  # type: ignore[type-arg]
    def known(value: object) -> bool:
        return not pd.isna(value)  # type: ignore[call-overload]

    return Car(
        ad["make_slug"],
        ad["model_slug"],
        int(ad["year"]),
        int(ad["mileage_km"]),
        ad["fuel"],
        float(ad["engine_l"]) if known(ad["engine_l"]) else None,
        ad["gearbox"],
        ad["body"] if known(ad["body"]) else None,
        ad["region"],
        bool(ad["damaged"]),
        bool(ad["not_running"]),
        int(ad["power_hp"]) if known(ad["power_hp"]) else None,
    )


def test_single_car_encoding_matches_the_training_frame(cars: pd.DataFrame) -> None:
    sample = cars[cars["source"] == "autoria"].head(60)
    encoder = Encoder.fit(cars)
    frame = encoder.transform(sample)
    assert list(frame.columns) == list(FEATURES)
    for position, (_, ad) in enumerate(sample.iterrows()):
        assert encoder.row(car_of(ad)) == pytest.approx(frame.iloc[position].tolist())


def test_dear_makes_get_higher_levels(cars: pd.DataFrame) -> None:
    makes = Encoder.fit(cars).makes
    assert makes["bmw"] > makes["toyota"] > makes["zaz"]


def test_training_levels_do_not_contain_the_cars_own_price(cars: pd.DataFrame) -> None:
    changed = cars.copy()
    changed.loc[0, "price_usd"] = 200_000
    before, after = fit_transform(cars)[1], fit_transform(changed)[1]
    assert after.loc[0, "model_level"] == before.loc[0, "model_level"]


def test_compact_trees_repeat_lightgbm(cars: pd.DataFrame) -> None:
    model = training.train(cars, rounds=ROUNDS)
    sample = cars.head(100)
    words = sample["words"].tolist()
    features = np.column_stack(
        [
            model.encoder.transform(sample),
            model.text.scores(words),
            [len(item) // 2 or -1 for item in words],
        ]
    )
    forest = Forest.from_boosters(model.boosters)
    restored = Forest.from_bytes(forest.to_bytes(), len(forest.right), forest.roots)
    for name, booster in model.boosters.items():
        ours = [restored.predict(name, row) for row in features]
        assert ours == pytest.approx(booster.predict(features), abs=1e-5)


def test_thresholds_never_round_down() -> None:
    for value in (2012.0000000000002, 0.1, -0.1, 35_000.00390625001):
        assert _round_up(value) >= value


def test_forest_rejects_truncated_files() -> None:
    with pytest.raises(ValueError, match="bytes of trees"):
        Forest.from_bytes(b"123", 2, {})


def test_evaluation_beats_the_median_and_keeps_the_promised_range(cars: pd.DataFrame) -> None:
    metrics = training.evaluate(cars, rounds=120).metrics
    assert metrics["model"]["median_error"] < metrics["baseline"]["median_error"]
    assert metrics["range_coverage"] == pytest.approx(0.8, abs=0.08)
    assert sum(band["cars"] for band in metrics["by_price"]) == metrics["test_cars"]


def test_copies_of_a_car_stay_in_one_fold(cars: pd.DataFrame) -> None:
    for inside, outside in training._folds(cars, 5):
        assert not set(cars[inside]["identity"]) & set(cars[outside]["identity"])


def test_estimate_follows_common_sense(predictor: Predictor) -> None:
    base = predictor.estimate(CAMRY)
    damaged = Car("toyota", "camry", 2016, 150_000, "petrol", 2.0, "automatic", "sedan",
                  "Київська", damaged=True)  # fmt: skip
    newer = Car("toyota", "camry", 2022, 60_000, "petrol", 2.0, "automatic", "sedan", "Київська")
    assert base.low <= base.mid <= base.high
    assert predictor.estimate(damaged).mid < base.mid < predictor.estimate(newer).mid


def test_unknown_details_are_allowed_but_unknown_models_are_not(predictor: Predictor) -> None:
    assert predictor.estimate(Car("bmw", "x5", 2015, 180_000)).mid > 0
    with pytest.raises(UnknownModelError):
        predictor.estimate(Car("bmw", "x99", 2015, 180_000))


def test_published_files_are_valid_json_without_nan(model_dir: Path) -> None:
    for name in ("model.json", "deals.json", "golden.json"):
        text = (model_dir / name).read_text("utf-8")
        assert json.loads(text)
        assert "NaN" not in text


@pytest.mark.parametrize(
    ("price", "rounded"), [(1_234.0, 1_230), (1_235.0, 1_240), (12_325.0, 12_350), (9_970.0, 9_950)]
)
def test_round_price(price: float, rounded: int) -> None:
    assert round_price(price) == rounded


def test_errors_are_relative_to_the_real_price() -> None:
    result = training.errors(np.array([100.0, 200.0]), np.array([110.0, 100.0]))
    assert result["median_error"] == pytest.approx(0.3)
    assert result["within_10"] == 0.5

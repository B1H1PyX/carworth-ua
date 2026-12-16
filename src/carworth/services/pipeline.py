"""One training run: clean ads in, published model files out."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from carworth.data.cleaning import clean
from carworth.domain.car import Car
from carworth.model import artifact
from carworth.model.training import ROUNDS, evaluate, out_of_fold, train
from carworth.services.deals import find_deals

# Cover what the two implementations could read differently: markup, case, negation, digits.
DESCRIPTIONS = (
    None,
    "Гарний стан, не битий, не фарбований. Торг біля капота",
    "Потребує ремонту двигуна!<br />Гниль порогів, масложор",
    "Авто в отличном состоянии, без вложений, 1 хозяин, тел. 067 000 00 00",
    "Комп'ютерна діагностика, ПОВНА комплектація &amp; шкіряний салон. Full LED",
)


class QualityError(RuntimeError):
    """The new model is not good enough to replace the published one."""


def run(
    ads: pd.DataFrame, out: Path, *, rounds: int = ROUNDS, check: bool = True
) -> dict[str, Any]:
    cars = clean(ads)
    evaluation = evaluate(cars, rounds=rounds)
    if check:
        ensure_quality(evaluation.metrics)
    # The published model learns from every car; the metrics above come from the hold-out.
    model = train(cars, rounds=rounds, margin=evaluation.margin)
    predictor = artifact.write(out, model, cars, evaluation.metrics, datetime.now(UTC))
    deals = find_deals(
        cars,
        out_of_fold(cars, evaluation.margin, rounds=rounds),
        predictor.estimate,
        predictor.read_codes,
    )
    artifact.write_json(out / "deals.json", deals)
    artifact.write_json(out / "golden.json", golden(predictor))
    return {"cars": len(cars), "deals": len(deals), **evaluation.metrics}


def ensure_quality(metrics: dict[str, Any]) -> None:
    """Bad input data must not silently replace a working model."""
    model, baseline = metrics["model"], metrics["baseline"]
    if model["median_error"] >= baseline["median_error"]:
        raise QualityError(f"no better than the median baseline: {model} vs {baseline}")
    if abs(metrics["range_coverage"] - metrics["range_target"]) > 0.03:
        raise QualityError(f"price range is off target: {metrics['range_coverage']}")


def golden(predictor: artifact.Predictor, cars: int = 200) -> list[dict[str, Any]]:
    """Inputs and answers that the browser implementation must reproduce exactly."""
    items = predictor.meta["catalogue"]
    step = max(1, len(items) // cars)
    cases = []
    for number, item in enumerate(items[::step]):
        make, model = item["key"].split("|", 1)
        car = {
            "make_slug": make,
            "model_slug": model,
            "year": item["years"][number % 3],
            "mileage_km": 5_000 + 17_345 * (number % 19),
            "fuel": item["fuel"],
            "engine_l": item["engine"],
            "gearbox": item["gearbox"],
            "body": item["body"],
            "region": item["region"] if number % 4 else None,
            "damaged": number % 11 == 0,
            "not_running": number % 29 == 0,
            "power_hp": item["power"],
        }
        description = DESCRIPTIONS[number % len(DESCRIPTIONS)]
        answer = predictor.estimate(Car(**car, text=predictor.read(description)))
        cases.append(
            {"car": car, "description": description, "price": [answer.low, answer.mid, answer.high]}
        )
    return cases

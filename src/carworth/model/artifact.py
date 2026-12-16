"""The published model: ``model.json`` (tables, catalogue, metrics), ``trees.bin``, ``text.bin``."""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from carworth import __version__
from carworth.domain.car import BODIES, FUELS, GEARBOXES, Car, Text
from carworth.domain.words import word_codes
from carworth.model.encoder import Encoder
from carworth.model.text import TextModel
from carworth.model.training import COLUMNS, PriceModel
from carworth.model.trees import Forest

# Models with fewer ads are not offered in the form: there is too little to learn from.
MIN_ADS = 10


@dataclass(frozen=True, slots=True)
class Estimate:
    low: int
    mid: int
    high: int
    similar_ads: int


class UnknownModelError(LookupError):
    """The car's make and model are not in the catalogue."""


class Predictor:
    """Prices one car from the published files, with the same arithmetic as the browser."""

    def __init__(self, meta: Mapping[str, Any], forest: Forest, text: TextModel) -> None:
        self.meta = meta
        self._forest = forest
        self._text = text
        self._encoder = Encoder.from_dict(meta["encoder"])
        self._ads = {item["key"]: int(item["ads"]) for item in meta["catalogue"]}

    @classmethod
    def load(cls, directory: Path) -> Predictor:
        meta = json.loads((directory / "model.json").read_text("utf-8"))
        data = (directory / "trees.bin").read_bytes()
        weights = np.frombuffer((directory / "text.bin").read_bytes(), np.int8)
        return cls(
            meta,
            Forest.from_bytes(data, meta["trees"]["nodes"], meta["trees"]["roots"]),
            TextModel(weights, float(meta["text_scale"])),
        )

    def read(self, description: str | None) -> Text | None:
        return self.read_codes(word_codes(description))

    def read_codes(self, codes: Sequence[int]) -> Text | None:
        return Text(self._text.score(codes), len(codes)) if codes else None

    def estimate(self, car: Car) -> Estimate:
        if car.model_key not in self._ads:
            raise UnknownModelError(car.model_key)
        text = car.text or Text(0.0, -1)
        row = [*self._encoder.row(car), text.score, float(text.words)]
        low, mid, high = sorted(self._forest.predict(name, row) for name in ("low", "mid", "high"))
        margin = float(self.meta["margin"])
        return Estimate(
            low=round_price(math.exp(min(low - margin, mid))),
            mid=round_price(math.exp(mid)),
            high=round_price(math.exp(max(high + margin, mid))),
            similar_ads=self._ads[car.model_key],
        )


def round_price(price: float) -> int:
    """To the nearest $50 (or $10 for cheap cars): more digits would be false precision."""
    step = 10 if price < 2_000 else 50
    return math.floor(price / step + 0.5) * step


def write(
    directory: Path,
    model: PriceModel,
    cars: pd.DataFrame,
    metrics: Mapping[str, Any],
    trained_at: datetime,
) -> Predictor:
    forest = Forest.from_boosters(model.boosters)
    meta = {
        "version": __version__,
        "trained_at": trained_at.isoformat(timespec="seconds"),
        "cars": len(cars),
        "features": list(COLUMNS),
        "fuels": list(FUELS),
        "gearboxes": list(GEARBOXES),
        "bodies": list(BODIES),
        "margin": round(model.margin, 6),
        "text_scale": model.text.scale,
        "metrics": dict(metrics),
        "encoder": model.encoder.to_dict(),
        "mileage_by_year": {
            str(year): int(km) for year, km in cars.groupby("year")["mileage_km"].median().items()
        },
        "catalogue": catalogue(cars),
        "trees": {"nodes": len(forest.right), "roots": forest.roots},
    }
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "trees.bin").write_bytes(forest.to_bytes())
    (directory / "text.bin").write_bytes(model.text.weights.tobytes())
    write_json(directory / "model.json", meta)
    return Predictor(meta, forest, model.text)


def catalogue(cars: pd.DataFrame) -> list[dict[str, Any]]:
    """Every model the form offers, with the configuration most of its ads have."""
    items = []
    for key, group in cars.groupby("model_key"):
        if len(group) < MIN_ADS:
            continue
        items.append(
            {
                "key": key,
                "make": _mode(group["make"]),
                "model": _mode(group["model"]),
                "ads": len(group),
                "median": int(group["price_usd"].median()),
                "years": [int(group["year"].quantile(q)) for q in (0.01, 0.5, 0.99)],
                "fuel": _mode(group["fuel"]),
                "engine": _mode(group["engine_l"]),
                "power": _mode(group["power_hp"]),
                "gearbox": _mode(group["gearbox"]),
                "body": _mode(group["body"]),
                "region": _mode(group["region"]),
            }
        )
    return sorted(items, key=lambda item: (str(item["make"]), str(item["model"])))


def write_json(path: Path, payload: object) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False), "utf-8"
    )
    tmp.replace(path)


def _mode(values: pd.Series[Any]) -> Any:
    common = values.mode()
    if common.empty:
        return None
    first = common.iloc[0]
    return first.item() if hasattr(first, "item") else first

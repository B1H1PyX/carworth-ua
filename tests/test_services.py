from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from carworth import cli
from carworth.api.app import create_app
from carworth.domain.car import Car, Text
from carworth.model.artifact import Estimate, Predictor
from carworth.services import pipeline
from carworth.services.deals import find_deals

PRICE = Estimate(low=8_000, mid=10_000, high=12_000, similar_ads=100)


def deals(cars: pd.DataFrame, published: Estimate = PRICE, **first: object) -> list[dict[str, Any]]:
    ads = cars.assign(price_usd=10_000, damaged=0)
    for column, value in first.items():
        ads.loc[0, column] = value
    expected = pd.DataFrame({"low": 8_000.0, "mid": 10_000.0, "high": 12_000.0}, ads.index)
    return find_deals(ads, expected, lambda _car: published, lambda _codes: Text(0.1, 3))


def test_deal_is_an_ad_below_the_range(cars: pd.DataFrame) -> None:
    assert deals(cars) == []
    (deal,) = deals(cars, price_usd=7_000)
    assert (deal["price"], deal["low"], deal["mid"]) == (7_000, 8_000, 10_000)
    assert deal["engine"] is None
    assert deal["text"] == [0.1, 3]


@pytest.mark.parametrize(
    "first",
    [
        {"price_usd": 5_900},
        {"price_usd": 7_000, "damaged": 1},
        {"price_usd": 7_000, "not_running": 1},
    ],
)
def test_suspicious_and_damaged_cars_are_not_deals(
    cars: pd.DataFrame, first: dict[str, object]
) -> None:
    assert deals(cars, **first) == []


def test_published_model_must_agree(cars: pd.DataFrame) -> None:
    lower = Estimate(low=6_500, mid=7_500, high=9_000, similar_ads=100)
    assert deals(cars, lower, price_usd=7_000) == []


@pytest.mark.parametrize(("error", "coverage"), [(0.2, 0.8), (0.1, 0.6)])
def test_bad_models_are_rejected(error: float, coverage: float) -> None:
    metrics = {
        "model": {"median_error": error},
        "baseline": {"median_error": 0.15},
        "range_coverage": coverage,
        "range_target": 0.8,
    }
    with pytest.raises(pipeline.QualityError):
        pipeline.ensure_quality(metrics)


def test_golden_cases_repeat(model_dir: Path, predictor: Predictor) -> None:
    for case in json.loads((model_dir / "golden.json").read_text("utf-8")):
        answer = predictor.estimate(Car(**case["car"], text=predictor.read(case["description"])))
        assert [answer.low, answer.mid, answer.high] == case["price"]


@pytest.fixture
def client(predictor: Predictor) -> TestClient:
    return TestClient(create_app(predictor))


def test_api_prices_a_car(client: TestClient) -> None:
    car = {"make_slug": "bmw", "model_slug": "x5", "year": 2018, "mileage_km": 120_000}
    body = client.post("/api/estimate", json=car).json()
    assert body["low"] <= body["mid"] <= body["high"]
    assert body["currency"] == "USD"


@pytest.mark.parametrize(
    ("change", "status"),
    [
        ({"year": 1900}, 422),
        ({"fuel": "coal"}, 422),
        ({"extra": 1}, 422),
        ({"model_slug": "x"}, 404),
    ],
)
def test_api_rejects_bad_input(client: TestClient, change: dict[str, object], status: int) -> None:
    car = {"make_slug": "bmw", "model_slug": "x5", "year": 2018, "mileage_km": 120_000}
    assert client.post("/api/estimate", json=car | change).status_code == status


def test_api_describes_the_model(client: TestClient) -> None:
    assert client.get("/api/health").json()["status"] == "ok"
    assert len(client.get("/api/models").json()) == 3
    assert "baseline" in client.get("/api/metrics").json()


def test_cli_reports_a_rejected_model(
    database: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:  # fmt: skip
    def reject(*_args: object) -> dict[str, object]:
        raise pipeline.QualityError("too weak")

    monkeypatch.setattr(pipeline, "run", reject)
    assert cli.main(["train", "--db", str(database), "--out", str(tmp_path)]) == 1
    assert "too weak" in capsys.readouterr().err


def test_cli_trains(
    database: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:  # fmt: skip
    monkeypatch.setattr(pipeline, "run", lambda ads, _out: {"cars": len(ads)})
    assert cli.main(["train", "--db", str(database), "--out", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out) == {"cars": 49}


def test_api_reads_the_description(client: TestClient) -> None:
    car = {"make_slug": "bmw", "model_slug": "x5", "year": 2018, "mileage_km": 120_000}
    bad = {"description": "Потребує ремонту двигуна, гниль"}
    plain = client.post("/api/estimate", json=car).json()
    described = client.post("/api/estimate", json=car | bad).json()
    assert described["mid"] < plain["mid"]
    too_long = client.post("/api/estimate", json=car | {"description": "я" * 10_001})
    assert too_long.status_code == 422

from __future__ import annotations

import gzip
from pathlib import Path

import httpx
import pandas as pd
import pytest
import respx

from carworth.data import snapshot
from carworth.data.cleaning import clean


def test_load_skips_ads_that_left_the_market(database: Path) -> None:
    assert len(snapshot.load(database)) == 49


def test_load_explains_a_missing_database(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="carworth fetch"):
        snapshot.load(tmp_path / "none.db")


@respx.mock
def test_download_unpacks_the_snapshot(tmp_path: Path) -> None:
    respx.get(snapshot.SNAPSHOT_URL).respond(content=gzip.compress(b"database"))
    with httpx.Client() as client:
        target = snapshot.download(tmp_path / "new" / "cars.db", client)
    assert target.read_bytes() == b"database"
    assert [path.name for path in target.parent.iterdir()] == ["cars.db"]


@respx.mock
@pytest.mark.parametrize("response", [httpx.Response(500), httpx.Response(200, content=b"broken")])
def test_failed_download_keeps_the_old_file(tmp_path: Path, response: httpx.Response) -> None:
    target = tmp_path / "cars.db"
    target.write_bytes(b"old")
    respx.get(snapshot.SNAPSHOT_URL).mock(return_value=response)
    with httpx.Client() as client, pytest.raises((httpx.HTTPStatusError, OSError)):
        snapshot.download(target, client)
    assert target.read_bytes() == b"old"
    assert len(list(tmp_path.iterdir())) == 1


@pytest.mark.parametrize(
    "change",
    [
        {"price_usd": 100},
        {"price_usd": 900_000},
        {"year": 1960},
        {"mileage_km": 2_000_000},
        {"title": "BMW X5 на запчастини"},
        {"title": "Camry РОЗСТРОЧКА без банку"},
        {"title": "Lanos після ДТП"},
    ],
)
def test_clean_drops_prices_that_are_not_for_a_whole_car(
    ads: pd.DataFrame, change: dict[str, object]
) -> None:
    assert len(clean(ads.head(1))) == 1
    assert clean(ads.head(1).assign(**change)).empty


def test_clean_rounds_engine_and_marks_the_same_car(ads: pd.DataFrame) -> None:
    twice = pd.concat([ads.iloc[[1]], ads.iloc[[1]].assign(source="olx", price_usd=5_000)])
    cars = clean(twice)
    assert cars["engine_l"].tolist() == [2.0, 2.0]
    assert cars["identity"].nunique() == 1

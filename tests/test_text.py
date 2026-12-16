from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from carworth.domain.words import word_codes
from carworth.model.artifact import Predictor
from carworth.model.text import TextModel
from tests.conftest import packed


# CarScope UA has the same cases: both projects must hash words identically.
@pytest.mark.parametrize(
    ("text", "codes"),
    [
        ("", ()),
        (None, ()),
        ("стан", (10610,)),
        ("не битий, стан", (10610, 14793)),
        ("Гарний стан,<br />нова гума 2024", (10610, 12329, 12798, 51259)),
        ("067 123 45 67", ()),
    ],
)
def test_word_codes_match_carscope(text: str | None, codes: tuple[int, ...]) -> None:
    assert word_codes(text) == codes


def test_text_model_finds_which_word_matters() -> None:
    words = [packed("стан гниль"), packed("стан ідеал"), b""] * 400
    model = TextModel.fit(words, np.array([-0.3, 0.3, 0.0] * 400))
    [rust] = word_codes("гниль")
    [ideal] = word_codes("ідеал")
    assert model.score([rust]) < -0.1
    assert model.score([ideal]) > 0.1
    assert model.scores([b""]).tolist() == [0.0]
    assert model.scores([words[0]])[0] == pytest.approx(model.score(word_codes("стан гниль")))


def test_text_model_without_any_descriptions() -> None:
    model = TextModel.fit([b"", b""], np.array([0.1, -0.1]))
    assert model.scores([packed("стан")]).tolist() == [0.0]


def test_bad_condition_lowers_the_estimate(predictor: Predictor) -> None:
    good = predictor.read("Гарний стан, не битий")
    bad = predictor.read("Потребує ремонту двигуна, гниль")
    assert good is not None
    assert bad is not None
    assert good.score > bad.score + 0.1
    assert predictor.read("123") is None


def test_published_weights_fit_the_hash(model_dir: Path) -> None:
    assert (model_dir / "text.bin").stat().st_size == 65_536


def test_cleaning_tolerates_missing_details(ads: pd.DataFrame, cars: pd.DataFrame) -> None:
    assert ads["words"].isna().any()
    assert cars["words"].map(type).eq(bytes).all()

"""Writes the tiny model used by the browser tests: ``python -m tests.make_web_fixture``."""

from __future__ import annotations

from pathlib import Path

from carworth.services import pipeline
from tests.conftest import market

TARGET = Path(__file__).parent.parent / "web" / "fixtures"

if __name__ == "__main__":
    pipeline.run(market(), TARGET, rounds=10, check=False)
    (TARGET / "deals.json").unlink()

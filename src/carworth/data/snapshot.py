"""Training data: the public database snapshot that CarScope UA publishes every day."""

from __future__ import annotations

import gzip
import logging
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import httpx
import pandas as pd

logger = logging.getLogger(__name__)

SNAPSHOT_URL = "https://github.com/B1H1PyX/carscope-ua/releases/download/database/carscope.db.gz"
# Ads seen in the crawls of the last days; older ones are sold or removed.
ACTIVE_DAYS = 4
_QUERY = """
SELECT source, url, title, make, model, make_slug, model_slug, year, price_usd, mileage_km,
       fuel, engine_l, gearbox, body, city, region, accident, photo_url,
       d.power_hp, d.drivable, d.words
FROM listings
LEFT JOIN listing_details AS d ON d.listing_id = listings.id
WHERE price_usd IS NOT NULL AND year IS NOT NULL AND mileage_km IS NOT NULL
  AND last_seen_at >= datetime((SELECT max(last_seen_at) FROM listings), ?)
ORDER BY id
"""


def download(target: Path, client: httpx.Client, url: str = SNAPSHOT_URL) -> Path:
    """Fetch and unpack the snapshot; the old file stays until the new one is complete."""
    target.parent.mkdir(parents=True, exist_ok=True)
    packed = target.with_suffix(".gz.tmp")
    unpacked = target.with_suffix(".tmp")
    try:
        with client.stream("GET", url, follow_redirects=True) as response:
            response.raise_for_status()
            with packed.open("wb") as file:
                for chunk in response.iter_bytes():
                    file.write(chunk)
        with gzip.open(packed, "rb") as source, unpacked.open("wb") as out:
            shutil.copyfileobj(source, out)
        unpacked.replace(target)
    finally:
        packed.unlink(missing_ok=True)
        unpacked.unlink(missing_ok=True)
    logger.info("snapshot saved to %s (%.0f MB)", target, target.stat().st_size / 1e6)
    return target


def load(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"{path} not found, run `carworth fetch` first")
    with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as connection:
        return pd.read_sql_query(_QUERY, connection, params=(f"-{ACTIVE_DAYS} days",))

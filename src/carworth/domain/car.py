"""What the model knows about a car, and the closed lists it understands."""

from __future__ import annotations

from dataclasses import dataclass

FUELS = ("petrol", "diesel", "gas_petrol", "hybrid", "electric", "other")
GEARBOXES = ("manual", "automatic")
BODIES = (
    "sedan", "hatchback", "wagon", "suv", "minivan", "coupe", "convertible", "pickup", "van",
    "other",
)  # fmt: skip
MISSING = -1.0


@dataclass(frozen=True, slots=True)
class Car:
    make_slug: str
    model_slug: str
    year: int
    mileage_km: int
    fuel: str | None = None
    engine_l: float | None = None
    gearbox: str | None = None
    body: str | None = None
    region: str | None = None
    damaged: bool = False

    @property
    def model_key(self) -> str:
        return f"{self.make_slug}|{self.model_slug}"


def generation_key(model_key: str, year: int) -> str:
    """Model within a four-year window: a rough stand-in for its generation."""
    return f"{model_key}|{year // 4}"


def code(value: str | None, options: tuple[str, ...] | list[str]) -> float:
    """Position in a closed list; trees split on it as a plain number."""
    return float(options.index(value)) if value is not None and value in options else MISSING

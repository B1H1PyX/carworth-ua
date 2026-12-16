"""JSON API over the published model files."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from carworth import __version__
from carworth.data.cleaning import MAX_MILEAGE_KM, POWER_RANGE, YEAR_RANGE
from carworth.domain.car import Car
from carworth.model.artifact import Predictor, UnknownModelError


class CarIn(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    make_slug: str = Field(min_length=1, max_length=64, examples=["toyota"])
    model_slug: str = Field(min_length=1, max_length=96, examples=["camry"])
    year: int = Field(ge=YEAR_RANGE[0], le=YEAR_RANGE[1])
    mileage_km: int = Field(ge=0, le=MAX_MILEAGE_KM)
    fuel: Literal["petrol", "diesel", "gas_petrol", "hybrid", "electric", "other"] | None = None
    engine_l: float | None = Field(default=None, gt=0, le=10)
    gearbox: Literal["manual", "automatic"] | None = None
    body: (
        Literal[
            "sedan", "hatchback", "wagon", "suv", "minivan", "coupe", "convertible", "pickup",
            "van", "other",
        ]
        | None
    ) = None  # fmt: skip
    region: str | None = Field(default=None, max_length=48)
    damaged: bool = False
    not_running: bool = False
    power_hp: int | None = Field(default=None, ge=POWER_RANGE[0], le=POWER_RANGE[1])
    description: str | None = Field(default=None, max_length=10_000)


class EstimateOut(BaseModel):
    low: int
    mid: int
    high: int
    similar_ads: int
    currency: Literal["USD"] = "USD"


def get_predictor(request: Request) -> Predictor:
    predictor: Predictor = request.app.state.predictor
    return predictor


CurrentPredictor = Annotated[Predictor, Depends(get_predictor)]


def create_app(predictor: Predictor) -> FastAPI:
    app = FastAPI(title="CarWorth UA", version=__version__)
    app.state.predictor = predictor

    @app.get("/api/health")
    def health(model: CurrentPredictor) -> dict[str, Any]:
        return {"status": "ok", "trained_at": model.meta["trained_at"], "cars": model.meta["cars"]}

    @app.get("/api/models")
    def models(model: CurrentPredictor) -> list[dict[str, Any]]:
        return list(model.meta["catalogue"])

    @app.get("/api/metrics")
    def metrics(model: CurrentPredictor) -> dict[str, Any]:
        return dict(model.meta["metrics"])

    @app.post("/api/estimate", response_model=EstimateOut)
    def estimate(car: CarIn, model: CurrentPredictor) -> EstimateOut:
        try:
            text = model.read(car.description)
            result = model.estimate(Car(**car.model_dump(exclude={"description"}), text=text))
        except UnknownModelError as exc:
            raise HTTPException(404, f"No such model: {exc}") from exc
        return EstimateOut(
            low=result.low, mid=result.mid, high=result.high, similar_ads=result.similar_ads
        )

    return app

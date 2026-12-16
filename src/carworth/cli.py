"""Command line entry point: ``carworth fetch | train | serve``."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import httpx

from carworth.data import snapshot
from carworth.model.artifact import Predictor
from carworth.services import pipeline

DATABASE = Path("data/carscope.db")
MODEL_DIR = Path("web/public/model")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="carworth", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    fetch = sub.add_parser("fetch", help="download the latest CarScope UA database")
    fetch.add_argument("--db", type=Path, default=DATABASE)

    train = sub.add_parser("train", help="train, evaluate and export the model")
    train.add_argument("--db", type=Path, default=DATABASE)
    train.add_argument("--out", type=Path, default=MODEL_DIR)

    serve = sub.add_parser("serve", help="run the JSON API")
    serve.add_argument("--model", type=Path, default=MODEL_DIR)
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)
    logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    if args.command == "fetch":
        with httpx.Client(timeout=60) as client:
            snapshot.download(args.db, client)
        return 0
    if args.command == "train":
        try:
            report = pipeline.run(snapshot.load(args.db), args.out)
        except pipeline.QualityError as exc:
            print(f"model rejected: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(report, indent=2))
        return 0

    import uvicorn

    from carworth.api.app import create_app

    uvicorn.run(create_app(Predictor.load(args.model)), host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# CarWorth UA

What is a used car in Ukraine really listed for? CarWorth learns from about 367,000 AUTO.RIA and
OLX ads and answers with a market price, a price range and the reasons behind them. It also lists
ads priced below the market.

The model runs entirely in the browser, so the site is static and car details never leave the page.
The interface is in Ukrainian and English.

![Estimate page](docs/estimate.png)

## How good is it?

Measured on 36,628 held-out cars (model trained on 16 December 2026):

| | CarWorth | Median of the same model and year |
|---|---|---|
| Median error | **11.5%** | 13.0% |
| Estimates within 20% of the price | **73%** | 68% |
| Prices inside the predicted range (target 80%) | **79.7%** | - |

The exact numbers of the current model are on the site's accuracy page.

Known limits:

- It predicts **asking** prices, not sale prices.
- It cannot see condition, trim or photos. That is why the error on cars under $5,000 is about 19%.
- An ad below the range is a reason to look closer, not proof of a bargain.

## How it works

```mermaid
flowchart LR
  A[CarScope UA snapshot] --> B[Clean ads]
  B --> C[Encode features]
  C --> D[3 LightGBM quantile models]
  D --> E{Beats the baseline?}
  E -- yes --> F[model.json + trees.bin]
  E -- no --> G[Run fails, old site stays]
  F --> H[Browser]
  F --> I[FastAPI]
```

Decisions worth a look:

- **No leaks through duplicates.** One in five cars is advertised more than once. Copies of a car
  always land in the same split ([cleaning.py](src/carworth/data/cleaning.py)).
- **Thousands of models as numbers.** Make, model and generation become smoothed price levels,
  computed out of fold so that a car never sees its own price
  ([encoder.py](src/carworth/model/encoder.py)).
- **An honest range.** The 10% and 90% quantile models are calibrated on separate cars so that the
  range holds about 80% of prices ([training.py](src/carworth/model/training.py)).
- **LightGBM without a server.** Trees are exported to 1.35 MB of typed arrays
  ([trees.py](src/carworth/model/trees.py)) and walked in
  [TypeScript](web/src/model.ts). Tests require the same prices from Python and the browser.
- **Ads are judged by a model that has not seen them.** Otherwise the model would partly memorise
  a low price and hide the deal ([deals.py](src/carworth/services/deals.py)).

## Run it

Python 3.11+ and Node 24.

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
carworth fetch    # download the CarScope UA database
carworth train    # train, evaluate and export to web/public/model
npm --prefix web install
npm --prefix web run dev
```

The API uses the same files: `carworth serve`, then open http://127.0.0.1:8000/docs.

```bash
curl -s http://127.0.0.1:8000/api/estimate -H 'content-type: application/json' \
  -d '{"make_slug": "toyota", "model_slug": "camry", "year": 2018, "mileage_km": 120000}'
```

## Checks

```bash
ruff check src tests && mypy && pytest --cov
npm --prefix web test
```

Tests use a synthetic market and need no network. After changing the model format, refresh the
browser fixture with `python -m tests.make_web_fixture`.

## Data

Ads come from [CarScope UA](https://github.com/B1H1PyX/carscope-ua), a sister project that crawls
public listings. This is a study project, not affiliated with AUTO.RIA or OLX, and its estimates
are not an official appraisal.

## License

[MIT](LICENSE)

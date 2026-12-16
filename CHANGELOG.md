# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.2.0] - 2026-12-16

### Added

- The model reads the ad's description. On held-out cars under $5,000 the median error falls from
  24.0% to 19.5%.
- Ad text field in the calculator with the words that moved the price. The text stays in the browser.
- Horsepower and "does not run" as inputs.
- Accuracy page: the same cars priced with and without the ad text.

### Tested and left out

- Photo embeddings: no measurable gain over form fields and text.

## [0.1.0] - 2026-12-16

### Added

- Training pipeline on the CarScope UA snapshot: cleaning, out-of-fold target encoding, three
  LightGBM quantile models, a conformally calibrated price range, and a hold-out comparison with
  a median baseline.
- Quality gate: a model that does not beat the baseline is not published.
- Compact model format evaluated both by Python and in the browser, with parity tests.
- Site in Ukrainian and English: estimate, price factors, price curves, ads below market, accuracy.
- JSON API with FastAPI.
- CI and a weekly train-and-publish workflow.

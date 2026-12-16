# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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

# Audit Exception Mix Decomposition Lab

AI-assisted independent synthetic technical demonstration for audit leaders, data governance teams and forensic analytics practitioners. A growing exception rate can reflect a shift toward complex transactions, rather than worsening controls. This end-to-end diagnostic distinguishes raw portfolio movements from like-for-like changes without hiding missing denominators.

## Run
Python 3.12, no third-party API keys or actual client data.
```sh
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
# Unix: source .venv/bin/activate
python -m pip install -r requirements.txt
python mix.py
python -m unittest -v
uvicorn app:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. Replay scenarios, choose reference mix, examine components and export full segment evidence.

## Problem and method
- Four fictional segments, known risk heterogeneity. 10,000 transactions in each period, fixed denominators. Independent binomial exception counts per segment and period. Baseline rates 1.5%, 4.5%, 12%, 24%.
- Mix reversal: all segment probabilities improve by 20%, while high-complexity and manual-review share rises. Control deterioration: unchanged mix, 25% higher segment rates. Mix-only: unchanged rates with different shares. Missing segment: no current manual-review observations.
- For period t, crude rate = sum(w_t × r_t). Standardized delta = sum(w_ref × (r_1 - r_0)) with declared baseline, pooled or equal target weights; same weights in both periods. No arbitrary reweighting of unobserved segments.
- Exact symmetric decomposition: raw delta = sum((w_1+w_0)/2 × (r_1-r_0)) + sum((r_1+r_0)/2 × (w_1-w_0)). These within-rate and mix effects allocate interaction symmetrically. Unlike the bridge, standardized delta uses the selected fixed target.
- Conditional parametric bootstrap: draw binomial counts at each observed segment probability with fixed observed denominators, percentile 95% intervals. Replay 600 draws; benchmark 450. Independent Bernoulli assumptions; sparse/zero events, correlated transactions, changing definitions, misclassified strata and estimated reference weights can invalidate uncertainty. Not causal and not a test of true controls.
- Missing segment yields HOLD even if raw rates exist; no zero imputation or dropping segments. Report raw separately.

## Architecture
```
Synthetic counts → validation → decomposition/standardization
                 → conditional bootstrap + held scenario
                 → FastAPI review/benchmark/CSV
                 → responsive browser comparison and bridge
```

## Reproducible measurement
300 paired seed families per scenario, 51000–51299, 450 bootstrap draws. Baseline-mix fixed target. Full values in benchmark.json.

| Scenario | Mean crude change | Mean standardized change | Fixed-mix oracle | 95% interval coverage |
|---|---:|---:|---:|---:|
| Mix reversal | +3.617 pp | -1.109 pp | -1.110 pp | 97.33% |
| Control deterioration | +1.403 pp | +1.403 pp | +1.388 pp | 96.00% |
| Mix only | +5.913 pp | +0.003 pp | 0.000 pp | 97.00% |
| Missing segment | +0.590 pp | HOLD | — | — |

In the mix-reversal scenario all 300 raw changes were positive, all 300 fixed baseline-mix changes negative. Mean bridge: -1.708 pp within rate, +5.325 pp mix. Raw RMSE **to the fixed-mix target** 4.740 pp vs 0.279 pp for standardization; the crude rate is not a biased estimate of its own estimand. All 300 missing-segment comparisons held. Mix-only direction varies around zero: opposing signs alone do not prove a meaningful change. Results are synthetic scenario-specific; intervals are not guaranteed for actual audit data.

## API
```sh
curl 'http://127.0.0.1:8000/api/review?scenario=mix_reversal&seed=44&reference=baseline'
curl 'http://127.0.0.1:8000/api/benchmark'
curl 'http://127.0.0.1:8000/api/evidence.csv?scenario=missing_segment'
```
Validated inputs, evidence denominators, period rates, reference and component output. Automated unit, integration, static and CSV tests include exact decomposition, hold logic and full benchmark regeneration. Local prototype, no account management or persistence. Before actual use, agree on unchanged numerator/denominator definitions, segment mapping, target reference population, exposure and uncertainty methods; investigate any missing or changed data. An exception is not proof of misconduct or a measure of regulatory compliance.

Public visibility is not a license grant. No root license supplied. Dependencies retain their own licenses.

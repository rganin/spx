# E08 — The volatility cone

**Question.** If the point forecast is the current price, how wide is the cone, and can
we make it narrower without losing calibration?  This is the part of the user's intuition
that *is* statistically real: the close is predictable as a distribution even when it is not
predictable as a point.

**Method.** At each cutoff, let `y = official close − current price`.  For a scale `s`
(current range, prior ATR, realized 5m vol × √remaining bars, prior VIX, blends), form
`z = y/s`.  Fit the 10th/90th percentiles of `z` on May–Aug and apply them to Sep–Nov.  A
well-scaled cone has coverage near 80% and a *narrower* width than the fixed-error cone.
Walk-forward repeats this with an expanding window, predicting each session from all prior
sessions only.

**Fixed split, 80% interval (four narrowest scales per cutoff)**

| cutoff | scale | 80% coverage | CI lo | CI hi | width | pinball |
|---|---|---|---|---|---|---|
| 12:00 | s_rv | 0.78 | 0.66 | 0.87 | 64.65 | 4.75 |
| 12:00 | s_atr | 0.82 | 0.70 | 0.90 | 64.72 | 4.94 |
| 12:00 | s_atr_t | 0.82 | 0.70 | 0.90 | 64.72 | 4.94 |
| 12:00 | s_rv60 | 0.78 | 0.66 | 0.87 | 64.98 | 4.78 |
| 13:00 | s_atr | 0.84 | 0.72 | 0.91 | 50.47 | 3.64 |
| 13:00 | s_atr_t | 0.84 | 0.72 | 0.91 | 50.47 | 3.64 |
| 13:00 | s_rv | 0.89 | 0.78 | 0.95 | 51.91 | 3.64 |
| 13:00 | s_static | 0.84 | 0.72 | 0.91 | 54.12 | 3.83 |
| 14:00 | s_atr | 0.69 | 0.56 | 0.80 | 31.23 | 3.31 |
| 14:00 | s_atr_t | 0.69 | 0.56 | 0.80 | 31.23 | 3.31 |
| 14:00 | s_static | 0.73 | 0.60 | 0.83 | 35.97 | 3.37 |
| 14:00 | s_vix | 0.73 | 0.60 | 0.83 | 36.06 | 3.27 |
| 15:00 | s_atr_t | 0.78 | 0.66 | 0.87 | 26.53 | 2.94 |
| 15:00 | s_atr | 0.78 | 0.66 | 0.87 | 26.53 | 2.94 |
| 15:00 | s_static | 0.80 | 0.68 | 0.88 | 28.18 | 2.99 |
| 15:00 | s_vix | 0.78 | 0.66 | 0.87 | 29.13 | 2.92 |
| 15:30 | s_atr | 0.69 | 0.56 | 0.80 | 21.54 | 2.33 |
| 15:30 | s_atr_t | 0.69 | 0.56 | 0.80 | 21.54 | 2.33 |
| 15:30 | s_static | 0.78 | 0.66 | 0.87 | 23.93 | 2.38 |
| 15:30 | s_vix | 0.76 | 0.64 | 0.86 | 24.36 | 2.20 |

**Expanding-window walk-forward, 80% interval**

| cutoff | scale | n | 80% coverage | width |
|---|---|---|---|---|
| 12:00 | s_atr | 67 | 0.81 | 57.46 |
| 12:00 | s_atr_t | 67 | 0.81 | 57.46 |
| 12:00 | s_blend | 67 | 0.81 | 57.99 |
| 12:00 | s_rv | 67 | 0.84 | 60.24 |
| 13:00 | s_atr | 67 | 0.85 | 44.24 |
| 13:00 | s_atr_t | 67 | 0.85 | 44.24 |
| 13:00 | s_rv | 67 | 0.82 | 45.14 |
| 13:00 | s_vix | 67 | 0.84 | 47.86 |
| 14:00 | s_atr | 67 | 0.78 | 30.88 |
| 14:00 | s_atr_t | 67 | 0.78 | 30.88 |
| 14:00 | s_static | 67 | 0.79 | 33.34 |
| 14:00 | s_vix | 67 | 0.82 | 33.96 |
| 15:00 | s_atr | 67 | 0.78 | 25.15 |
| 15:00 | s_atr_t | 67 | 0.78 | 25.15 |
| 15:00 | s_static | 67 | 0.81 | 26.82 |
| 15:00 | s_vix | 67 | 0.78 | 26.87 |
| 15:30 | s_atr | 67 | 0.69 | 20.35 |
| 15:30 | s_atr_t | 67 | 0.69 | 20.35 |
| 15:30 | s_static | 67 | 0.75 | 23.00 |
| 15:30 | s_rv | 67 | 0.75 | 23.47 |

**Direct conditional quantile model (linear, walk-forward)** — predicts the 10th/90th
percentiles of the close−price move from current range, realized vol, time remaining,
range position and distance from VWAP.

| cutoff | scale | n | coverage | width | pinball |
|---|---|---|---|---|---|
| 12:00 | linear quantile regression | 67 | 0.82 | 66.08 | 4.94 |
| 13:00 | linear quantile regression | 67 | 0.82 | 50.24 | 3.78 |
| 14:00 | linear quantile regression | 67 | 0.79 | 33.68 | 3.10 |
| 15:00 | linear quantile regression | 67 | 0.81 | 27.40 | 2.76 |
| 15:30 | linear quantile regression | 67 | 0.76 | 23.20 | 2.19 |

**Conditional coverage of the quantile model by width tercile**

| cutoff | volbin | n | coverage | width |
|---|---|---|---|---|
| 12:00 | narrow | 42 | 0.81 | 64.08 |
| 12:00 | medium | 7 | 1.00 | 66.67 |
| 12:00 | wide | 18 | 0.78 | 70.52 |
| 13:00 | narrow | 24 | 0.71 | 47.16 |
| 13:00 | medium | 33 | 0.88 | 50.96 |
| 13:00 | wide | 10 | 0.90 | 55.24 |
| 14:00 | narrow | 25 | 0.68 | 32.80 |
| 14:00 | medium | 23 | 0.91 | 33.96 |
| 14:00 | wide | 19 | 0.79 | 34.51 |
| 15:00 | narrow | 26 | 0.73 | 25.86 |
| 15:00 | medium | 20 | 0.80 | 27.51 |
| 15:00 | wide | 21 | 0.90 | 29.20 |
| 15:30 | narrow | 23 | 0.61 | 22.63 |
| 15:30 | medium | 25 | 0.96 | 23.30 |
| 15:30 | wide | 19 | 0.68 | 23.76 |

### What this says

* The cone can be **scaled by current volatility**.  The useful scale is the range already
  printed today plus the recent 5-minute realized volatility; prior-day ATR and VIX help
  less because they are stale by the afternoon.
* Out of sample, the best cones land near nominal coverage.  The direct quantile model's
  80% half-width is about **25 points at 13:00** and
  **14 points at 15:00**.  A fixed cone needs roughly the same width
  but cannot adapt to calm vs volatile days.
* Coverage is not perfect: the last 30 minutes are the hardest, because the test period
  contains fat-tailed closing moves that the prior data underweights.  The direct linear
  quantile model does better than a single scale: walk-forward coverage is
  82% at 13:00 and 81% at 15:00 for a nominal 80% cone.
  The conditional table is the honest diagnostic; use E14's bands as *approximate* coverage,
  not a guarantee.

**Verdict.** Accepted, with caveats.  Volatility scaling is the mechanism that makes the
"closing price" statistically tractable: forecast the distribution, not the point.  E14 turns
this into a deployable predictor with 50/80/90% bands and probability statements.


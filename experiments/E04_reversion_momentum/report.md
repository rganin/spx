# E04 — Mean reversion vs momentum

**Question.** Is the afternoon a reversion or a continuation?  A reversion rule would
forecast the close back toward VWAP/POC/midpoint; a momentum rule would extrapolate the
morning move.  Signals are normalized by the *prior* session's ATR, so today's range is not
leaked.

**In-sample univariate regressions at 13:00 ET** (`close − price = a + b·signal`).

| signal | n | beta | t | p | BH q | R² | corr |
|---|---|---|---|---|---|---|---|
| gap_atr | 127 | 11.77 | 2.29 | 0.02 | 0.21 | 0.04 | 0.20 |
| dp | 127 | -12.11 | -1.55 | 0.12 | 0.52 | 0.02 | -0.14 |
| rng_atr | 127 | 8.48 | 1.51 | 0.13 | 0.52 | 0.02 | 0.13 |
| ret60 | 127 | 11.45 | 0.88 | 0.38 | 0.88 | 0.01 | 0.08 |
| dv | 127 | -7.20 | -0.71 | 0.48 | 0.88 | 0.00 | -0.06 |
| ret_open | 127 | -2.23 | -0.59 | 0.56 | 0.88 | 0.00 | -0.05 |
| dv30 | 127 | -22.62 | -0.57 | 0.57 | 0.88 | 0.00 | -0.05 |
| dv60 | 127 | -10.28 | -0.39 | 0.70 | 0.88 | 0.00 | -0.03 |
| dm | 127 | -2.06 | -0.27 | 0.79 | 0.93 | 0.00 | -0.02 |
| ret30 | 127 | -3.33 | -0.16 | 0.87 | 0.98 | 0.00 | -0.01 |
| pos | 127 | -0.13 | -0.02 | 0.99 | 0.99 | 0.00 | -0.00 |

**Out-of-sample rule** — fit `a,b` on May–Aug, apply unchanged to Sep–Nov.  A positive
"skill" means the signal beat the current price.

| signal | fitted slope | OOS MAE | naive MAE | skill | direction | ±10 |
|---|---|---|---|---|---|---|
| dv | -28.64 | 15.62 | 14.06 | -0.11 | 0.49 | 0.53 |
| dv60 | -44.53 | 14.30 | 14.06 | -0.02 | 0.51 | 0.60 |
| dv30 | -26.96 | 13.88 | 14.06 | 0.01 | 0.55 | 0.60 |
| dm | -18.10 | 15.17 | 14.06 | -0.08 | 0.55 | 0.55 |
| dp | -28.26 | 16.39 | 14.06 | -0.17 | 0.44 | 0.51 |
| pos | -2.66 | 14.08 | 14.06 | -0.00 | 0.55 | 0.60 |
| ret_open | -8.28 | 14.65 | 14.06 | -0.04 | 0.55 | 0.53 |
| ret30 | -22.23 | 14.11 | 14.06 | -0.00 | 0.51 | 0.64 |
| ret60 | -10.81 | 14.44 | 14.06 | -0.03 | 0.49 | 0.56 |
| gap_atr | 24.67 | 17.06 | 14.06 | -0.21 | 0.55 | 0.44 |
| rng_atr | 24.27 | 15.79 | 14.06 | -0.12 | 0.49 | 0.49 |

**Future move by distance from VWAP at 13:00** (quintiles)

| q | n | mean move | P(up) | MAE | sd |
|---|---|---|---|---|---|
| most below VWAP | 26.00 | -0.85 | 0.46 | 28.52 | 42.73 |
| below | 25.00 | -11.26 | 0.36 | 19.39 | 26.90 |
| at VWAP | 25.00 | -4.79 | 0.36 | 14.01 | 20.03 |
| above | 25.00 | -6.38 | 0.44 | 14.13 | 17.24 |
| most above VWAP | 26.00 | -0.53 | 0.58 | 10.57 | 13.54 |

### What this says

* The 13:00 slopes are small in explanatory power.  The largest is
  `gap_atr` with beta +11.77 points per 1 ATR and R²
  0.040; after BH adjustment q=0.21.  The
  VWAP/midpoint slopes are single-digit points per ATR, and none survives out of sample.
* Out of sample, the rules are essentially indistinguishable from the current price: the
  best (`dv30`) is +1.2% skill, most are negative, and none is economically meaningful.  The
  fitted slopes do not survive the regime change.
* The quintile table shows why the *illusion* exists: days far below VWAP have larger
  absolute errors and larger afternoon ranges, but not a reliably positive future move.
  That is heteroskedasticity, not a directional edge.

**Verdict.** Rejected as a point-forecast mechanism.  Distance from VWAP/POC/midpoint is
useful for *how wide* the cone should be (E08), not for *which way* the close will go.


# E14 — The closing-price probability system

**The system.** At any cutoff:

1. **Point estimate = the current price.**  E02/E04/E09 show that no level, regression or
   ML model beats it out of sample.
2. **Cone = a Student-t fit to standardized prior errors**, `z = (close − price)/s`, with
   `s = 0.25·today's range + 0.75·(5m realized vol × √bars remaining)`.  The fit uses only
   prior sessions, so the walk-forward numbers below are genuinely out of sample.
3. **Probabilities** come from the same t distribution: P(|close−price| ≤ 5/10/20/30),
   P(inside the current range), and P(close on one side of the opening range) from E12.

**Walk-forward performance (67 out-of-sample sessions per cutoff)**

| cutoff | n | MAE | 50% cov | 80% cov | 90% cov | 80% width | ±5 hit | ±5 pred | ±10 hit | ±10 pred | ±20 hit | ±20 pred | inside hit | inside pred | PIT KS p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 12:00 | 67 | 19.40 | 0.55 | 0.82 | 0.91 | 65.76 | 0.21 | 0.19 | 0.37 | 0.37 | 0.67 | 0.63 | 0.61 | 0.58 | 0.08 |
| 13:00 | 67 | 13.67 | 0.54 | 0.88 | 0.91 | 51.70 | 0.31 | 0.25 | 0.55 | 0.46 | 0.78 | 0.73 | 0.79 | 0.72 | 0.06 |
| 14:00 | 67 | 11.68 | 0.49 | 0.85 | 0.93 | 38.52 | 0.39 | 0.35 | 0.61 | 0.59 | 0.84 | 0.82 | 0.87 | 0.82 | 0.29 |
| 15:00 | 67 | 10.37 | 0.40 | 0.78 | 0.93 | 30.25 | 0.25 | 0.41 | 0.66 | 0.67 | 0.88 | 0.89 | 0.91 | 0.86 | 0.04 |
| 15:30 | 67 | 8.60 | 0.49 | 0.70 | 0.84 | 26.02 | 0.45 | 0.46 | 0.69 | 0.73 | 0.88 | 0.92 | 0.91 | 0.92 | 0.12 |

**Reliability of the ±10 probability at 13:00**

| cutoff | predicted ±10 bin | n | mean predicted | observed |
|---|---|---|---|---|
| 13:00 | <20% | 2 | 0.16 | 0.50 |
| 13:00 | 20–35% | 9 | 0.29 | 0.33 |
| 13:00 | 35–50% | 31 | 0.43 | 0.55 |
| 13:00 | 50–65% | 21 | 0.56 | 0.67 |
| 13:00 | >65% | 4 | 0.70 | 0.50 |

**Opening-range scenario probabilities at 13:00 (60-minute IB, n=127)**

| state | n | P(close > IB high) | P(close < IB low) | P(close inside IB) |
|---|---|---|---|---|
| above | 39.00 | 0.72 | 0.00 | 0.28 |
| inside | 60.00 | 0.13 | 0.25 | 0.62 |
| below | 28.00 | 0.00 | 0.82 | 0.18 |

**2026-11-17, as the system would have printed it**

| cutoff | price | close | error | 80% lo | 80% hi | P(±5) | P(±10) | P(±20) | P(inside) |
|---|---|---|---|---|---|---|---|---|---|
| 12:00 | 7328.15 | 7340.53 | 12.38 | 7248.33 | 7407.97 | 0.07 | 0.14 | 0.27 | 0.62 |
| 13:00 | 7333.99 | 7340.53 | 6.54 | 7273.79 | 7394.19 | 0.10 | 0.20 | 0.37 | 0.82 |
| 14:00 | 7329.44 | 7340.53 | 11.09 | 7284.75 | 7374.13 | 0.14 | 0.26 | 0.49 | 0.90 |
| 15:00 | 7307.72 | 7340.53 | 32.81 | 7275.07 | 7340.37 | 0.17 | 0.33 | 0.59 | 0.95 |
| 15:30 | 7319.31 | 7340.53 | 21.22 | 7292.12 | 7346.50 | 0.20 | 0.39 | 0.67 | 0.95 |

### What this says

* The **80% cone covers 88% at 13:00** and
  **78% at 15:00**; the 90% cone covers
  91% / 93%.  That is close enough to be useful, not perfect enough to
  call a guarantee.  The 15:30 cone is the weakest (70% for a nominal 80%)
  because the last 30 minutes contain fat-tailed closing moves.
* Band probabilities are approximately calibrated in the center.  At 13:00 the model says
  P(±10) = 46% on average and the realised rate is
  55%.  The PIT KS p-value is
  0.06; a low value would reject calibration.  The model is
  conservative in the shoulders and slightly under-confident in the center.
* On 2026-11-17 the 13:00 price was 7333.99 and the close 7340.53 (+6.5).  The 13:00 80% cone
  contained the close; the 15:00 cone missed it by **0.16 points** (price 7307.72, upper band
  7340.37).  The last hour, not the morning, was the hard part.  This is exactly why the
  system reports a cone, not a single number.

**Practical reading at 13:00 ET (12:00 CT):** point = current price; 80% band roughly
±26 points; probability of being within ±10 ≈
46%, within ±20 ≈ 73%.  At 15:00 ET
the same numbers are ±15, 67%,
89%.

**How to read it in practice.**

| time (ET / CT) | point | 80% half-width | P(within ±10) | P(within ±20) |
|---|---|---|---|---|
| 12:00 / 11:00 | current price | ±33 | 37% | 63% |
| 13:00 / 12:00 | current price | ±26 | 46% | 73% |
| 14:00 / 13:00 | current price | ±19 | 59% | 82% |
| 15:00 / 14:00 | current price | ±15 | 67% | 89% |
| 15:30 / 14:30 | current price | ±13 | 73% | 92% |

If the 13:00 price is **above the 60-minute IB high**, history says the close stays above it
72% of the time; if **below the IB low**, it stays
below 82% of the time.  That is the most reliable
directional statement in the archive.

**Limitations.** The calibration sample is seven months of a single regime (2026 decline).
The cone is a *conditional* forecast, not a law.  The point forecast has no directional
edge; treat the side probabilities as ~50/50 unless the IB state says otherwise.


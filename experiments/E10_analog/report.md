# E10 — Analog / chart-pattern matching

**Question.** Does the shape of the morning path repeat?  If a day "looks like" an
earlier day, does it close the same way relative to the current price?  This is the
quantitative version of lining up charts.

**Method.** Normalize the 5m close path from the open to the cutoff to 12 equally spaced
points in units of the prior ATR.  For each session (from the 61st onward), find the k nearest
prior sessions by Euclidean distance and predict `close − price` as the distance-weighted
average of their outcomes.  "Path + context" adds position in range, efficiency, VWAP
distance and range/ATR.  No future session is a neighbour.

**13:00 ET, distance-weighted**

| features | k | n | MAE | naive MAE | skill | ±10 | direction | 80% coverage | width |
|---|---|---|---|---|---|---|---|---|---|
| path shape | 5 | 67 | 15.61 | 13.67 | -0.14 | 0.49 | 0.57 | 0.66 | 38.12 |
| path shape | 10 | 67 | 15.04 | 13.67 | -0.10 | 0.46 | 0.55 | 0.69 | 41.20 |
| path shape | 20 | 67 | 14.75 | 13.67 | -0.08 | 0.45 | 0.54 | 0.76 | 43.21 |
| path shape | 40 | 67 | 14.08 | 13.67 | -0.03 | 0.51 | 0.57 | 0.84 | 47.91 |
| path + context | 5 | 67 | 15.80 | 13.67 | -0.16 | 0.48 | 0.49 | 0.63 | 39.99 |
| path + context | 10 | 67 | 14.84 | 13.67 | -0.09 | 0.48 | 0.58 | 0.73 | 42.12 |
| path + context | 20 | 67 | 14.72 | 13.67 | -0.08 | 0.49 | 0.54 | 0.78 | 43.69 |
| path + context | 40 | 67 | 13.95 | 13.67 | -0.02 | 0.51 | 0.57 | 0.84 | 47.75 |

**Best 13:00 configuration:** path + context, k=40, MAE 13.87 vs
13.67 naive (skill -0.015); 80% neighbour interval covers
84% with width 48 points.

**Nearest historical analogs to 2026-11-17 at 13:00**

| analog date | close − price | range pos | efficiency | distance |
|---|---|---|---|---|
| 2026-07-29 | -55.24 | 0.35 | 0.23 | 0.64 |
| 2026-07-27 | 18.72 | 0.08 | 0.30 | 0.69 |
| 2026-09-04 | -6.25 | 0.43 | 0.26 | 0.73 |
| 2026-09-28 | -17.55 | 0.60 | 0.12 | 0.74 |
| 2026-10-14 | -9.53 | 0.17 | 0.25 | 0.76 |
| 2026-09-29 | 11.14 | 0.12 | 0.29 | 0.79 |
| 2026-09-23 | 2.38 | 0.06 | 0.48 | 0.83 |
| 2026-06-03 | -13.42 | 0.29 | 0.26 | 0.89 |

### What this says

* Analog matching does **not** beat the current price.  The best configuration at 13:00 has
  skill -0.015; most are between −5% and +1%.  The morning shape simply does not
  carry enough information about the 3-hour-later close.
* The neighbor spread is informative but wide: an 80% analog interval is about
  48 points at 13:00, comparable to the volatility cone (E08), not tighter.
* 2026-11-17 is a good illustration: its closest analogs do not cluster near the eventual
  +5-point outcome; the correct call came from the level, not from the pattern.

**Verdict.** Rejected as a point-forecast mechanism.  Chart-shape similarity is a useful
*description* and a way to generate scenarios, but it does not add predictive edge over the
current price.  (This is also a warning against selecting the analog that "looks right" after
the fact.)


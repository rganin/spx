# E15 — Robustness and multiple-testing audit

**Question.** With this many variants, which findings are real and which are the best of
many coin flips?  We collect the headline claims, apply Benjamini-Hochberg, and split the
three most important effects by period.

**Claims and corrected significance**

| claim | effect | p (one-sided) | BH q | supports & q<5% | n | detail |
|---|---|---|---|---|---|---|
| POC improves on current price at 13:00 | 6.10 | 1.00 | 1.00 | False | 127 | ΔMAE=+6.10 (negative is better) |
| at 14:00, P(|close-price|≤20) > 50% | 0.82 | 0.00 | 0.00 | True | 127 | 104/127; 95% CI 74-88% |
| IB: state above predicts close above the IB | 0.72 | 0.00 | 0.00 | True | 39 | conditional 72% vs base 9% |
| IB: state below predicts close below the IB | 0.82 | 0.00 | 0.00 | True | 28 | conditional 82% vs base 15% |
| at 13:00, P(|close-price|≤20) > 50% | 0.69 | 0.00 | 0.00 | True | 127 | 88/127; 95% CI 61-77% |
| midpoint improves on current price at 13:00 | 6.71 | 1.00 | 1.00 | False | 127 | ΔMAE=+6.71 (negative is better) |
| GEX peak strike improves on spot at 13:00 | 6.49 | 1.00 | 1.00 | False | 34 | ΔMAE=+6.49 |
| last-10m: top-20% range fades | 5.08 | 0.00 | 0.01 | True | 28 | 22/28 down, mean -5.1 |
| VWAP improves on current price at 13:00 | 4.45 | 1.00 | 1.00 | False | 127 | ΔMAE=+4.45 (negative is better) |
| gap down fills more than 50% | 0.39 | 0.07 | 0.19 | False | 54 | 21/54 |
| last-10m: bottom-20% bounces | -1.47 | 0.84 | 1.00 | False | 26 | 16/26 up, mean -1.5 |
| at 14:00, P(|close-price|≤10) > 50% | 0.54 | 0.19 | 0.46 | False | 127 | 69/127; 95% CI 46-63% |
| at 13:00, P(|close-price|≤10) > 50% | 0.47 | 0.30 | 0.60 | False | 127 | 60/127; 95% CI 39-56% |
| gap up fills more than 50% | 0.53 | 0.32 | 0.60 | False | 73 | 39/73 |
| close mod 5 is non-uniform | 0.06 | 0.70 | 1.00 | False | 127 | KS test |
| last-10m reverts toward 13:00 price | 0.10 | 0.36 | 0.61 | False | 65 | corr and Wilcoxon on distance improvement |
| training-mean drift improves on price at 13:00 | -0.00 | 0.51 | 0.79 | False | 55 | paired t-test on absolute errors |

**Period split**

| period | n | within10_1300 | within20_1300 | top10_down | top10_n | bot10_up | bot10_n | ib_above | ib_below |
|---|---|---|---|---|---|---|---|---|---|
| May–Aug | 72 | 0.43 | 0.64 | 0.65 | 17 | 0.67 | 18 | 0.73 | 0.81 |
| Sep–Nov | 55 | 0.53 | 0.76 | 1.00 | 11 | 0.50 | 8 | 0.71 | 0.83 |

### What this says

* **5 of 17 claims survive** a 5% BH correction.  The
  survivors are: within ±20 at 13:00 and 14:00, opening-range persistence (both sides), and
  the late-day fade of highs.  The losers include VWAP/POC/midpoint as point forecasts, the
  GEX peak, the round-number law, gap fills, the bottom-quintile bounce, the "within ±10 at
  13:00" claim (47%, p=0.30), and the training-mean drift.
* The strongest and most stable result is **not a point forecast** — it is the information
  clock: at 13:00 ET the close is within ±20 of the current price ~72% of the time, and the
  probability rises broadly with time.  Within ±10 is only 47% at 13:00; it becomes a
  majority only around 13:15–13:30.
* The **opening-range state** is the most useful directional classifier: above the 60-minute
  IB high at 13:00, the close stays above it ~72% of the time; below the IB low, it stays
  below ~82%.  This holds in both halves of the sample.
* The **last-10-minute fade of highs** survives correction but is concentrated on up days and
  is the kind of effect that can disappear in a bull regime.  Do not treat it as a law.
* The number of tests matters: a p=0.01 result among hundreds of variants is not impressive.
  This audit covers the 17 *headline* claims, not every exploratory variant; treat the
  remaining results in the per-experiment `results.csv` files as exploratory until they are
  replicated on new data.  The five survivors also have a plausible mechanism and a stable
  sign.

**Verdict.** The archive supports a *probabilistic* closing-price system, not an exact
prediction.  The robust mechanisms are (1) time-of-day information decay, (2) volatility-
scaled cones, and (3) opening-range regime persistence.  Everything else is either weak,
regime-dependent, or rejected.


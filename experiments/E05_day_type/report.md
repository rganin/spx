# E05 — Day-type conditioning

**Question.** The user's intuition is regime-dependent: on a trending morning the close
should stay near the current price; on a choppy morning it should revert to the middle.  Is
there a day-type switch that improves the point forecast?

**Definition.** *Efficiency* = |price − open| / path length from 09:30 to the cutoff.  High
efficiency = directional morning; low = choppy.  Range/ATR uses the prior session's ATR.
Both are causal.  Groups are formed on the full sample for description; the switch threshold
is fitted on May–Aug only.

| dimension | group | n | price | midpoint | VWAP | POC | IB mid | mean move | P(up) |
|---|---|---|---|---|---|---|---|---|---|
| efficiency quartile | Q1 choppy | 32 | 16.41 | 19.99 | 19.81 | 20.19 | 20.29 | -0.86 | 0.47 |
| efficiency quartile | Q2 | 32 | 19.73 | 26.23 | 25.04 | 24.91 | 27.59 | -8.56 | 0.44 |
| efficiency quartile | Q3 | 31 | 13.43 | 15.23 | 14.58 | 15.51 | 24.55 | -6.28 | 0.32 |
| efficiency quartile | Q4 trending | 32 | 19.74 | 34.57 | 27.60 | 32.99 | 45.24 | -3.14 | 0.53 |
| range/ATR tercile | narrow | 43 | 14.54 | 16.49 | 16.34 | 16.83 | 18.23 | -6.99 | 0.47 |
| range/ATR tercile | normal | 42 | 16.82 | 22.60 | 20.82 | 22.65 | 24.67 | -2.64 | 0.36 |
| range/ATR tercile | wide | 42 | 20.79 | 33.32 | 28.41 | 31.06 | 45.74 | -4.41 | 0.50 |

**Fitted switch rules (13:00 ET).**  For each anchor and efficiency quantile, use the anchor
on one side and the current price on the other.  Ranked by *train* MAE, then evaluated once
on the untouched Sep–Nov sample.

Best train rule: **V when efficiency ≤ 0.035, else price**
(train MAE 20.06).  Test MAE 14.90 vs 14.06 for always-price;
skill -0.060.  Paired bootstrap ΔMAE = +0.85
(95% CI +0.13 to +1.83, p=0.01).

### What this says

* The groups behave exactly as volatility theory predicts: **trending mornings have wider
  afternoon dispersion**, so midpoint/VWAP/POC forecasts are terrible there.  Choppy
  mornings are calmer, but the midpoint still does not beat the current price.
* No train-selected switch survives out of sample.  The best in-sample rule has negative
  test skill, and its confidence interval includes zero.
* Day type is useful for the **width** of the cone (E08), not for the **center**.

**Verdict.** Rejected as a point-forecast switch.  Keep "trend vs range" as a conditioning
variable for interval width and for scenario probabilities, not as a signal to move the
point estimate.


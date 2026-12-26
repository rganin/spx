# E20 — Closing-price methods and the 94% strike band

**Question.** Can the close be determined from the day's highs and lows
1.5-2 hours before it prints?  The user allows any decomposition of the session and any
math, but wants the method that wins most often.

**Short answer.** There is no reliable *point* forecast beyond the current price.  The
reliable object is the **distribution**: a 90% Student-t band scaled by an EWMA of squared
5-minute returns.  At 14:30 it covers **94.5%** of the 127 sessions as 5-point strike
ranges, with a **median of 11 strikes**.  High/low variance estimators were tested; they
tie at 93.7% and do not add anything beyond the level of volatility.

### 1. Point forecasts, walk-forward (fit on prior sessions, score the next)

Top ten at 14:30, plus the naive last-price benchmark.  `p` is a paired bootstrap
probability that the MAE difference from naive is zero.  No model beats naive with p < 0.05
(the rows with small p are significantly *worse*); the ranking changes with the cutoff and
the month.

| model | mae | w10 | w15 | skill | p_vs_naive |
|---|---|---|---|---|---|
| holt | 10.559 | 0.612 | 0.761 | 0.025 | 0.517 |
| spectral | 10.704 | 0.657 | 0.791 | 0.011 | 0.793 |
| naive | 10.825 | 0.582 | 0.821 | 0.000 | 1.000 |
| pathkernel | 10.863 | 0.627 | 0.761 | -0.004 | 0.951 |
| shrink_POC | 11.449 | 0.597 | 0.806 | -0.058 | 0.009 |
| shrink_M | 11.572 | 0.582 | 0.716 | -0.069 | 0.005 |
| knn12 | 11.675 | 0.582 | 0.761 | -0.079 | 0.220 |
| shrink_O | 11.685 | 0.552 | 0.746 | -0.079 | 0.008 |
| shrink_V | 11.690 | 0.552 | 0.731 | -0.080 | 0.003 |
| trend60d | 11.722 | 0.552 | 0.716 | -0.083 | 0.143 |

The same search at 14:00 put `ridge_geom` first (10.90 vs 11.68 naive) and `holt` fifth;
at 14:30 `holt` was first and `ridge_geom` eighth.  Every paired-bootstrap interval included
zero.  The models tested: anchors (open, midpoint, VWAP, POC, prior close), shrinkage to each
anchor, ridge/lasso/elastic-net/Huber/PLS on range, momentum and section features, section
cross-interpolation, linear/log/polynomial/cubic-spline extrapolation, damped Holt, Kalman
local-linear trend, Fourier/spectral continuation, a damped-oscillator ("quantum") fit, k-NN
analogs, a Gaussian path-integral kernel, random forest / extra trees / gradient boosting /
MLP / SVR.  None survives.

**Why.** The 14:00-to-close move is close to a martingale.  Short-horizon reversal is visible
in-sample (the 13:45-14:00 return correlates -0.44 with the remaining move at 14:00), but it
does not survive walk-forward, and it is absent at 14:30.  Directional classifiers top out at
52-58% with unstable monthly accuracy.

### 2. The band, leave-one-out as 5-point strike ranges

| scale | coverage | med_strikes | mean_strikes |
|---|---|---|---|
| cc | 0.945 | 11.000 | 12.102 |
| rngrv | 0.937 | 11.000 | 12.535 |
| park | 0.937 | 11.000 | 11.772 |
| hl4 | 0.937 | 11.000 | 11.787 |
| rng | 0.929 | 12.000 | 13.299 |
| rv | 0.921 | 11.000 | 12.228 |
| gk | 0.921 | 11.000 | 11.850 |
| rs | 0.921 | 11.000 | 12.008 |

`rngrv` is the previous simulator scale (25% day range + 75% close-to-close vol).  `cc` is
the selected scale: 94.5% at 14:30 with 11 median strikes, and it is the best of the group
on the volatile tercile (92.9%) and in September (90.5%).  The high/low estimators
(Garman-Klass, Parkinson, Rogers-Satchell) and their ensemble `hl4` are the runner-up
(93.7% / 11); they are slightly better at 14:00 (92.9% vs 92.1%), but the lock is 14:30.
The previous `rngrv` scale ties `hl4` at 93.7% / 11 but has a heavier tail (mean 12.5 vs
11.8 strikes).

### 3. The selected method at each cutoff

| cutoff | coverage | med_strikes |
|---|---|---|
| 13:00 | 0.913 | 16.000 |
| 14:00 | 0.921 | 13.000 |
| 14:30 | 0.945 | 11.000 |
| 15:00 | 0.945 | 10.000 |

14:30 is the sweet spot for a 1.5-hour-ahead call: 11 median strikes at 94.5%.  At 14:00 the
same method needs 13 strikes and covers 92.1%; at 15:00 it is 10 strikes but only one hour of
lead time.

### 4. What the band is

For each day and cutoff:

```
s     = sqrt( EWMA_0.94( (log C_t - log C_{t-1})^2 ) ) * price * sqrt(bars_left)
z     = (close - price) / s
band  = price +/- t_0.95(z_fit) * s
range = round the band outward to the 5-point strike grid
```

The Garman-Klass / Parkinson / Rogers-Satchell per-bar variances were also tested.  They
give 93.7% at 11 median strikes, so the high/low path is not used.

The 14:30 call uses only bars up to 14:30.  The t-fit for a day excludes that day's close
(leave-one-out), so the archive scores the method honestly.

### Caveats

The archive is 127 sessions in one regime.  The 94.5% is leave-one-out over all 127
sessions; an expanding-window walk-forward over the last 67 sessions gives **92.5%** at
14:30 (14:00: 94.0%).  Coverage is not uniform: calm days 95.3% (8 median strikes), mid
95.2% (11), volatile 92.9% (16); September is the weak month at 85.7% walk-forward.  The
5-point centre strike is only 18% on its own, so the range is the claim.

